using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Net.NetworkInformation;

namespace Sokna.Prerequisites.Setup;

// Numeric SCM status, equivalent to the Maintenance ServiceController
// contract. No startup-policy change, recovery-policy change or process kill.
internal sealed class ApacheScm : IDisposable
{
    internal const uint Stopped=1, StartPending=2, StopPending=3, Running=4;
    [StructLayout(LayoutKind.Sequential)]
    internal struct Status
    {
        public uint Type, State, Accepted, Win32Exit, ServiceExit, Checkpoint, WaitHint, Pid, Flags;
    }
    internal sealed record Observation(string Action,uint State,uint Pid,uint Win32Exit,uint ServiceExit,uint Checkpoint,uint WaitHint,int Error);
    internal sealed class Failure : InvalidOperationException
    {
        public string Code {get;}
        public int NativeError {get;}
        public Failure(string code,int error=0):base("Apache: "+code+(error==0?"":" (SCM "+error+")")){Code=code;NativeError=error;}
    }
    [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)]private static extern IntPtr OpenSCManager(string? machine,string? database,uint access);
    [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)]private static extern IntPtr OpenService(IntPtr manager,string name,uint access);
    [DllImport("advapi32.dll",SetLastError=true)]private static extern bool CloseServiceHandle(IntPtr handle);
    [DllImport("advapi32.dll",SetLastError=true)]private static extern bool QueryServiceStatusEx(IntPtr service,int level,out Status status,int size,out int needed);
    [DllImport("advapi32.dll",SetLastError=true)]private static extern bool ControlService(IntPtr service,uint control,IntPtr status);
    [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)]private static extern bool StartService(IntPtr service,uint count,IntPtr args);
    private IntPtr manager,service;
    private readonly Action<Observation> record;
    internal ApacheScm(string name,Action<Observation> record)
    {
        this.record=record;
        manager=OpenSCManager(null,null,1);
        if(manager==IntPtr.Zero)throw Error("SCM_OPEN");
        service=OpenService(manager,name,0x0004|0x0010|0x0020);
        if(service==IntPtr.Zero){int e=Marshal.GetLastWin32Error();Dispose();throw new Failure("SERVICE_OPEN",e);}
    }
    private static Failure Error(string code)=>new(code,Marshal.GetLastWin32Error());
    internal Status Read(string action="QUERY",int error=0)
    {
        if(!QueryServiceStatusEx(service,0,out var s,Marshal.SizeOf<Status>(),out _))throw Error("SERVICE_QUERY");
        record(new(action,s.State,s.Pid,s.Win32Exit,s.ServiceExit,s.Checkpoint,s.WaitHint,error));
        return s;
    }
    private Status Wait(uint desired,uint pending)
    {
        // Bound by the existing 30-second budget. Report progress from
        // SCM checkpoints and fail promptly if the transition is refused.
        var clock=Stopwatch.StartNew();
        var last=Read("WAIT");uint checkpoint=last.Checkpoint;
        var progress=clock.Elapsed;
        while(last.State!=desired)
        {
            if(last.State!=pending)throw new Failure("UNEXPECTED_SERVICE_STATE",(int)last.Win32Exit);
            if(last.Checkpoint!=checkpoint){checkpoint=last.Checkpoint;progress=clock.Elapsed;}
            var hint=TimeSpan.FromMilliseconds(Math.Clamp(last.WaitHint,2000u,30000u));
            if(clock.Elapsed>=TimeSpan.FromSeconds(30)||clock.Elapsed-progress>hint)throw new Failure("SERVICE_TRANSITION_STALLED",(int)last.Win32Exit);
            Thread.Sleep(250);
            last=Read("WAIT");
        }
        return last;
    }
    internal void Stop()
    {
        var s=Read("BEFORE_STOP");
        if(s.State==Stopped)return;
        if(s.State==StartPending)s=Wait(Running,StartPending);
        if(s.State!=StopPending)
        {
            var ptr=Marshal.AllocHGlobal(28);
            try
            {
                if(!ControlService(service,1,ptr))
                {
                    int e=Marshal.GetLastWin32Error();
                    s=Read("STOP_REFUSED",e);
                    if(s.State==Stopped)return;
                    if(s.State!=StopPending)throw new Failure("STOP_REFUSED",e);
                }
                else Read("STOP_ACCEPTED");
            }
            finally{Marshal.FreeHGlobal(ptr);}
        }
        Wait(Stopped,StopPending);
    }
    internal void Start()
    {
        var s=Read("BEFORE_START");
        if(s.State==Running)return;
        if(s.State!=Stopped&&s.State!=StartPending)throw new Failure("START_WRONG_STATE",(int)s.Win32Exit);
        if(s.State==Stopped)
        {
            if(!StartService(service,0,IntPtr.Zero))
            {
                int e=Marshal.GetLastWin32Error();s=Read("START_REFUSED",e);
                if(s.State!=Running&&s.State!=StartPending)throw new Failure("START_REFUSED",e);
            }
            else Read("START_ACCEPTED");
        }
        Wait(Running,StartPending);
    }
    internal void ProveStopped(string executable,int port)
    {
        var clock=Stopwatch.StartNew();
        do
        {
            var s=Read("VERIFY_STOPPED");
            if(s.State!=Stopped)throw new Failure("SERVICE_RESTARTED_OR_NOT_STOPPED",(int)s.Win32Exit);
            // Match Maintenance's exact executable ownership rather than
            // terminating arbitrary httpd processes. Verify listener exit too.
            bool process=false;
            foreach(var p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(executable)))
            {
                using(p)
                {
                    try{if(string.Equals(p.MainModule?.FileName,executable,StringComparison.OrdinalIgnoreCase))process=true;}
                    catch(InvalidOperationException){} // exited during enumeration
                    catch(Win32Exception){if(!p.HasExited)throw new Failure("APACHE_PROCESS_OWNERSHIP_UNKNOWN");}
                }
            }
            bool listener=IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners().Any(x=>x.Port==port);
            if(!process&&!listener)return;
            Thread.Sleep(250);
        }while(clock.Elapsed<TimeSpan.FromSeconds(30));
        throw new Failure("APACHE_PROCESS_OR_LISTENER_REMAINS");
    }
    public void Dispose()
    {
        if(service!=IntPtr.Zero){CloseServiceHandle(service);service=IntPtr.Zero;}
        if(manager!=IntPtr.Zero){CloseServiceHandle(manager);manager=IntPtr.Zero;}
    }
    // Called only for a separately registered disposable QA service.
    internal static int NativeTest(string name,string executable,int port,string receipt)
    {
        var events=new List<Observation>();string result="INCOMPLETE";string? error=null;
        if(!name.StartsWith("SoknaApacheQa122-",StringComparison.Ordinal)||name=="SoknaApache")return 96;
        try
        {
            using var scm=new ApacheScm(name,events.Add);
            scm.Start();
            if(scm.Read().State!=Running)throw new Failure("QA_START_FAILED");
            scm.Stop();scm.ProveStopped(executable,port);
            scm.Stop(); // idempotent; no repeated ControlService call
            scm.Start();
            if(scm.Read().State!=Running)throw new Failure("QA_RESTART_FAILED");
            scm.Stop();scm.ProveStopped(executable,port);
            result="PASS";
        }
        catch(Failure ex){error=ex.Code;}
        catch(Exception ex){error=ex.GetType().Name;}
        System.IO.File.WriteAllText(receipt,System.Text.Json.JsonSerializer.Serialize(new{result,error,events,scope="DISPOSABLE_NATIVE_APACHE_SCM",production_authorized=false}));
        return result=="PASS"?0:97;
    }
}
