using Microsoft.Win32;
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Sokna.Prerequisites.Setup;

// Read-only detection. No PHP execution, setup requests, credentials in receipts,
// automatic adoption, migrations, directory creation, or service modification.
internal sealed record RegisteredService(string Name,string Status,string? Executable,string? Config,string? Root,string? Error);
internal sealed record InstallMarkers(string State,bool ConfigPresent,bool LockPresent,bool BindingPresent,bool LockValid,bool BindingValid,bool BindingCurrent,bool Legacy,string? AppData,string? WebVersion,string? Error);
internal sealed record InstallObservation(string SelectedRoot,string? DetectedRoot,RegisteredService Apache,RegisteredService Maria,string? DocumentRoot,int? ActualPort,bool? Wildcard,string? ActualData,string DataStatus,InstallMarkers Web,string State,string Reason,bool StandardLayout,bool CanInstall,bool CanRepair,bool CanRecover,bool CanEnableLan,string? LanNetwork,bool? LanEnabled,string StateStatus);

internal static class PrerequisiteInspection
{
    internal static string? Full(string? value)
    {
        if(string.IsNullOrWhiteSpace(value))return null;
        try { var x=Environment.ExpandEnvironmentVariables(value.Trim().Trim('"'));return Path.IsPathFullyQualified(x)?Path.TrimEndingDirectorySeparator(Path.GetFullPath(x)):null; }catch{return null;}
    }
    internal static bool Same(string? a,string? b) => Full(a) is { } left&&Full(b) is { } right&&string.Equals(left,right,StringComparison.OrdinalIgnoreCase);
    private static string? StandardRoot(string? exe,string component,string[] names)
    {
        if(exe==null||!names.Contains(Path.GetFileName(exe),StringComparer.OrdinalIgnoreCase))return null;
        var bin=Directory.GetParent(exe);
        var comp=bin?.Parent;var infra=comp?.Parent;var root=infra?.Parent;
        return bin?.Name.Equals("bin",StringComparison.OrdinalIgnoreCase)==true&&comp?.Name.Equals(component,StringComparison.OrdinalIgnoreCase)==true&&infra?.Name.Equals("Infrastructure",StringComparison.OrdinalIgnoreCase)==true?root?.FullName:null;
    }
    internal static RegisteredService Service(string name)
    {
        try
        {
            using var k=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+name);
            if(k==null)return new(name,"not_registered",null,null,null,null);
            var image=k.GetValue("ImagePath") as string;
            if(string.IsNullOrWhiteSpace(image))return new(name,"unknown",null,null,null,"service_image_missing");
            var argv=MariaBindPolicy.Argv(Environment.ExpandEnvironmentVariables(image));
            var exe=Full(argv.FirstOrDefault());
            var root=name=="SoknaApache"?StandardRoot(exe,"Apache",["httpd.exe"]):StandardRoot(exe,"MariaDB",["mysqld.exe","mariadbd.exe"]);
            var configs=new List<string>();
            var args=argv.Skip(1).ToList();
            using var pk=k.OpenSubKey("Parameters");
            if(pk?.GetValue("ConfigArgs") is string[] arr)args.AddRange(arr);
            else if(pk?.GetValue("ConfigArgs") is string raw&&!string.IsNullOrWhiteSpace(raw))args.AddRange(MariaBindPolicy.Argv("dummy.exe "+raw).Skip(1));
            for(int i=0;i<args.Count;i++)
            {
                string? f=null;
                if(name=="SoknaApache"&&args[i]=="-f"&&i+1<args.Count)f=args[++i];
                else if(name=="SoknaMariaDB"&&args[i].StartsWith("--defaults-file=",StringComparison.OrdinalIgnoreCase))f=args[i]["--defaults-file=".Length..];
                if(f!=null)configs.Add(Full(f)??"");
            }
            var unique=configs.Distinct(StringComparer.OrdinalIgnoreCase).ToArray();
            string? config=unique.Length==1&&unique[0].Length>0?unique[0]:null;
            return new(name,"registered",exe,config,root,exe==null?"service_executable_unresolved":config==null?"service_config_unresolved":null);
        }
        catch{return new(name,"unknown",null,null,null,"service_registry_unreadable");}
    }
    internal static string? SuggestedRoot()
    {
        var a=Service("SoknaApache");var m=Service("SoknaMariaDB");
        if(a.Status=="unknown"||m.Status=="unknown")return null;
        if(a.Status=="registered"&&m.Status=="registered")return Same(a.Root,m.Root)?a.Root:null;
        return a.Status=="registered"?a.Root:m.Status=="registered"?m.Root:null;
    }
    private static bool Present(string p) => File.Exists(p);
    private static bool Nonempty(string p) => Directory.Exists(p)&&Directory.EnumerateFileSystemEntries(p).Any();
    private static string Small(string p)
    {
        if(new FileInfo(p).Length>1024*1024)throw new InvalidDataException("file_too_large");
        return File.ReadAllText(p,new UTF8Encoding(false,true));
    }
    private static JsonDocument ReadJson(string p)=>JsonDocument.Parse(Small(p),new JsonDocumentOptions{MaxDepth=32});
    private static string? J(JsonElement e,string k) => e.ValueKind==JsonValueKind.Object&&e.TryGetProperty(k,out var v)&&v.ValueKind==JsonValueKind.String?v.GetString():null;
    private static bool Reparse(string path)
    {
        var p=path;
        while(p!=null)
        {
            if((File.Exists(p)||Directory.Exists(p))&&(File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)return true;
            p=Path.GetDirectoryName(p);
        }
        return false;
    }

    // Only the literal config emitted by Local setup (var_export or literal [])
    // is accepted. Never evaluate PHP or copy/adopt legacy files here.
    private sealed class PhpLiteral
    {
        private readonly string s;private int i;private int items;
        internal PhpLiteral(string text){s=text.TrimStart('\uFEFF');}
        private void White(){while(i<s.Length&&char.IsWhiteSpace(s[i]))i++;}
        private bool Eat(string value){White();if(!s.AsSpan(i).StartsWith(value,StringComparison.Ordinal))return false;i+=value.Length;return true;}
        private void Need(string value){if(!Eat(value))throw new InvalidDataException("config_literal_unrecognized");}
        private string Quote()
        {
            White();if(i>=s.Length||s[i]!='\'')throw new InvalidDataException("config_literal_unrecognized");
            i++;var b=new StringBuilder();
            while(i<s.Length)
            {
                char c=s[i++];
                if(c=='\'')return b.ToString();
                if(c=='\\'&&i<s.Length&&(s[i]=='\\'||s[i]=='\''))c=s[i++];
                b.Append(c);
            }
            throw new InvalidDataException("config_literal_unterminated");
        }
        private object? Value(int depth)
        {
            if(depth>24||++items>10000)throw new InvalidDataException("config_literal_bounds");
            White();
            if(i<s.Length&&s[i]=='\'')return Quote();
            string? end=null;
            if(Eat("array")){Need("(");end=")";}else if(Eat("["))end="]";
            if(end!=null)
            {
                var d=new Dictionary<string,object?>(StringComparer.Ordinal);int index=0;
                if(Eat(end))return d;
                while(true)
                {
                    var first=Value(depth+1);string key;object? value;
                    if(Eat("=>")){key=first switch{string t=>t,long n=>n.ToString(System.Globalization.CultureInfo.InvariantCulture),_=>throw new InvalidDataException("config_key_invalid")};value=Value(depth+1);}
                    else{key=(index++).ToString(System.Globalization.CultureInfo.InvariantCulture);value=first;}
                    if(!d.TryAdd(key,value))throw new InvalidDataException("config_duplicate_key");
                    if(Eat(end))return d;
                    Need(",");if(Eat(end))return d;
                }
            }
            if(Eat("true"))return true;if(Eat("false"))return false;if(Eat("NULL")||Eat("null"))return null;
            White();int start=i;if(i<s.Length&&s[i]=='-')i++;
            while(i<s.Length&&char.IsAsciiDigit(s[i]))i++;
            if(i>start&&long.TryParse(s[start..i],out var number))return number;
            throw new InvalidDataException("config_literal_unrecognized");
        }
        internal Dictionary<string,object?> Parse()
        {
            Need("<?php");if(Eat("declare")){Need("(");Need("strict_types");Need("=");Need("1");Need(")");Need(";");}
            Need("return");var d=Value(0) as Dictionary<string,object?>??throw new InvalidDataException("config_not_array");Need(";");Eat("?>");White();
            if(i!=s.Length)throw new InvalidDataException("config_extra_code");return d;
        }
    }
    private static string? Get(Dictionary<string,object?> d,string section,string key)
        =>d.TryGetValue(section,out var obj)&&obj is Dictionary<string,object?> sub&&sub.TryGetValue(key,out var v)&&v is string t?t:null;

    internal static InstallMarkers Markers(string root,string web)
    {
        var config=Path.Combine(root,"config.php");var marker=Path.Combine(root,"install.lock");var binding=Path.Combine(web,".sokna-installation.json");
        bool legacy=false, c=false,l=false,b=false,lv=false,bv=false,current=false;
        string? version=null,data=null;
        try
        {
            if(!Present(config)&&!Present(marker)&&Same(web,Path.Combine(root,"Web"))&&Directory.GetParent(root) is { } parent)
            {
                var oldC=Path.Combine(parent.FullName,"config.php");var oldL=Path.Combine(parent.FullName,"install.lock");
                if(Present(oldC)||Present(oldL)){config=oldC;marker=oldL;legacy=true;}
            }
            c=Present(config);l=Present(marker);b=Present(binding);
            if(Present(Path.Combine(web,"VERSION.txt")))version=Small(Path.Combine(web,"VERSION.txt")).Trim();
            if(!c&&!l&&!b)return new("new",c,l,b,false,false,false,legacy,null,version,null);
            if(!c)return new("inconsistent",c,l,b,false,false,false,legacy,null,version,"config_missing");
            if(Reparse(config)||(l&&Reparse(marker))||(b&&Reparse(binding)))throw new InvalidDataException("identity_reparse_path");
            var cfg=new PhpLiteral(Small(config)).Parse();
            var id=Get(cfg,"installation","id");
            data=Full(Get(cfg,"app","data_dir"));
            if(string.IsNullOrWhiteSpace(id)||!cfg.ContainsKey("db")||!cfg.ContainsKey("app"))
                return new("partial",c,l,b,false,false,false,legacy,data,version,"config_identity_missing");
            if(l){using var j=ReadJson(marker);lv=J(j.RootElement,"format")=="sokna-install-lock-v3"&&J(j.RootElement,"installation_id")==id;}
            if(b){using var j=ReadJson(binding);bv=lv&&J(j.RootElement,"format")=="sokna-local-installation-binding-v1"&&J(j.RootElement,"installation_id")==id;current=bv&&!string.IsNullOrWhiteSpace(version)&&J(j.RootElement,"web_version")==version;}
            var state=!lv?"partial":b&&!bv?"inconsistent":current?"installed":"existing";
            if(legacy&&state=="installed")state="legacy";
            if(state=="installed"&&(!Present(Path.Combine(web,"public","index.php"))||!Present(Path.Combine(web,"public","login.php"))||!Present(Path.Combine(web,"bootstrap.php"))))
                return new("partial",c,l,b,lv,bv,current,legacy,data,version,"web_payload_incomplete");
            return new(state,c,l,b,lv,bv,current,legacy,data,version,state=="installed"?null:state=="legacy"?"legacy_parent_markers":state=="existing"?"binding_not_current":"identity_not_verified");
        }
        catch{return new("inconsistent",c,l,b,lv,bv,current,legacy,data,version,"identity_unreadable_or_unsupported");}
    }

    internal static InstallObservation Inspect(string selected)
    {
        var root=Full(selected)??throw new InvalidOperationException("مسیر ریشه معتبر نیست.");
        var a=Service("SoknaApache");var m=Service("SoknaMariaDB");var detected=SuggestedRoot();
        string? conf= a.Status=="registered"?a.Config:Path.Combine(root,"Infrastructure","Apache","conf","httpd.conf");
        string? ini= m.Status=="registered"?m.Config:Path.Combine(root,"Data","MariaDB","my.ini");
        string? doc=null,dat=null,network=null;int? port=null;bool? wildcard=null,lanEnabled=null;
        var statePath=Path.Combine(root,"Infrastructure","infrastructure-state.json");
        var stateStatus="missing";bool stateMatches=true;
        try{
            if(Present(statePath)){
                using var j=ReadJson(statePath);var s=j.RootElement;
                stateMatches=J(s,"format")=="sokna-infrastructure-state-v1"&&Same(J(s,"root"),root);
                if(stateMatches&&s.TryGetProperty("paths",out var p)){
                    stateMatches=Same(J(p,"apache"),Path.Combine(root,"Infrastructure","Apache"))&&Same(J(p,"mariadb"),Path.Combine(root,"Infrastructure","MariaDB"))&&Same(J(p,"local_web_root"),Path.Combine(root,"Web"))&&Same(J(p,"mariadb_data"),Path.Combine(root,"Data","MariaDB"));
                }
                else stateMatches=false;
                stateStatus=stateMatches?"matches":"mismatch";
            }
        }catch{stateMatches=false;stateStatus="unreadable";}
        try{
            if(conf!=null&&Present(conf)){
                var text=Small(conf);
                var docs=Regex.Matches(text,"(?im)^[ \\t]*DocumentRoot[ \\t]+\"([^\"]+)\"[ \\t]*\\r?$");
                if(docs.Count==1)doc=Full(docs[0].Groups[1].Value);
                var listener=Regex.Matches(text,@"(?im)^[ \t]*Listen[ \t]+(127\.0\.0\.1|0\.0\.0\.0):([0-9]+)[ \t]*\r?$");
                if(listener.Count==1&&Regex.Matches(text,@"(?im)^[ \t]*Listen[ \t]+").Count==1&&int.TryParse(listener[0].Groups[2].Value,out int p)&&p>=1024&&p<=65535){port=p;wildcard=listener[0].Groups[1].Value=="0.0.0.0";}
            }
            if(ini!=null&&Present(ini)){
                var iniText=Small(ini);
                if(!Regex.IsMatch(iniText,@"(?im)^[ \t]*!include")){
                    var matches=Regex.Matches(iniText,@"(?im)^[ \t]*datadir[ \t]*=[ \t]*([^\r\n;#]+)");
                    if(matches.Count>0){var dirs=matches.Select(x=>Full(x.Groups[1].Value)).Distinct(StringComparer.OrdinalIgnoreCase).ToArray();if(dirs.Length==1)dat=dirs[0];}
                }
            }
        }catch{}
        var expectedWeb=Path.Combine(root,"Web");var expectedData=Path.Combine(root,"Data","MariaDB");
        var markerRoot=doc!=null&&string.Equals(Path.GetFileName(doc),"public",StringComparison.OrdinalIgnoreCase)?Path.GetDirectoryName(doc):null;
        var web=Markers(markerRoot!=null?Path.GetDirectoryName(markerRoot)??root:root,markerRoot??expectedWeb);
        var dataStatus="unknown";
        try{
            if(dat!=null)dataStatus=Directory.Exists(Path.Combine(dat,"mysql"))?"present":Nonempty(dat)?"unknown":"missing";
            else if(m.Status=="not_registered")dataStatus=Directory.Exists(Path.Combine(expectedData,"mysql"))?"present":Nonempty(expectedData)?"unknown":"missing";
        }catch{}
        bool servicesAbsent=a.Status=="not_registered"&&m.Status=="not_registered";
        bool knownA=a.Status=="not_registered"||(a.Status=="registered"&&Same(a.Root,root)&&Same(a.Config,Path.Combine(root,"Infrastructure","Apache","conf","httpd.conf")));
        bool knownM=m.Status=="not_registered"||(m.Status=="registered"&&Same(m.Root,root)&&Same(m.Config,Path.Combine(expectedData,"my.ini"))&&Same(dat,expectedData));
        bool layout=knownA&&knownM&&stateMatches&&(doc==null?a.Status=="not_registered":Same(doc,Path.Combine(expectedWeb,"public")))&&(dat==null?m.Status=="not_registered":Same(dat,expectedData));
        try{if(Reparse(root)||Reparse(expectedWeb)||Reparse(expectedData)||Reparse(Path.Combine(root,"Infrastructure")))layout=false;}catch{layout=false;}
        bool footprints=true;
        try{footprints=Nonempty(Path.Combine(root,"Infrastructure"))||Nonempty(expectedWeb)||Nonempty(Path.Combine(root,"Data"))||web.State!="new"||Present(statePath);}catch{}
        bool fresh=servicesAbsent&&layout&&!footprints&&dataStatus=="missing";
        bool repair=layout&&dataStatus=="present"&&(!servicesAbsent);
        bool recover=layout&&dataStatus=="present"&&servicesAbsent;
        var state=fresh?"new":!layout?"path_conflict":recover?"recoverable":repair?"existing":"review";
        try{
            var lp=LanAccess.Load(Path.Combine(root,"Infrastructure"));lanEnabled=lp.Enabled;network=lp.Enabled?lp.Network:null;
        }catch{}
        bool canLan=layout&&a.Status=="registered"&&m.Status=="registered"&&port!=null&&dataStatus=="present"&&web.State=="installed"&&lanEnabled!=null;
        var reason=state=="path_conflict"?"مسیر انتخابی با تنظیمات یا سرویس ثبت‌شده یکسان نیست؛ هیچ تغییری اعمال نمی‌شود.":state=="new"?"زیرساخت موجود در این مسیر شناسایی نشد.":state=="recoverable"?"داده موجود است؛ مسیر بازیابی زیرساخت را انتخاب کنید.":state=="existing"?"زیرساخت موجود شناسایی شد؛ نصب جدید مجاز نیست.":"وضعیت نصب ناقص یا نامشخص است؛ ابتدا جزئیات را بررسی کنید.";
        return new(root,detected,a,m,doc,port,wildcard,dat??(servicesAbsent?expectedData:null),dataStatus,web,state,reason,layout,fresh,repair,recover,canLan,network,lanEnabled,stateStatus);
    }

    internal static string LanReason(InstallObservation x)
    {
        if(!x.StandardLayout)return "مسیر سرویس‌ها یا پیکربندی با مسیر انتخابی یکسان نیست. مسیر شناسایی‌شده و جزئیات را بررسی کنید.";
        if(x.Apache.Status!="registered")return "سرویس Apache ثبت نشده است؛ ابتدا زیرساخت را آماده یا بازیابی کنید.";
        if(x.DocumentRoot==null||x.ActualPort==null)return "مسیر واقعی DocumentRoot یا پورت Apache قابل احراز نیست.";
        if(x.Maria.Status!="registered"||x.DataStatus!="present")return "مسیر داده MariaDB قابل احراز نیست؛ وضعیت زیرساخت را بررسی کنید.";
        if(x.Web.State=="legacy")return "نصب تاریخی معتبر پیدا شد. از آدرس localhost خود سامانه، ادامه نصب موجود را کامل کنید؛ نصب جدید انجام ندهید.";
        if(x.Web.State=="existing")return "نسخه Web موجود نیاز به تکمیل اتصال هویت نصب دارد. از localhost گزینه ادامه نصب موجود را انتخاب کنید.";
        if(x.Web.State!="installed")return "وضعیت Local Web: "+WebLabel(x.Web.State)+"؛ "+(x.Web.State=="new"?"ابتدا Local Web را از localhost نصب کنید.":"نصب جدید انجام ندهید؛ هویت یا فایل‌های نصب را بررسی کنید.");
        if(x.LanEnabled==null)return "تنظیمات ذخیره‌شده شبکه قابل خواندن نیست؛ نیاز به بررسی دارد.";
        return "آماده بررسی تنظیم شبکه خصوصی؛ سلامت واقعی فایروال هنگام اعمال احراز می‌شود.";
    }
    internal static string WebLabel(string state)=>state switch{"installed"=>"نصب معتبر","existing"=>"نصب موجود؛ نیازمند تکمیل","legacy"=>"نصب تاریخی معتبر","partial"=>"نصب ناقص","inconsistent"=>"هویت ناسازگار","new"=>"نصب شناسایی نشد",_=>"نامشخص"};

    // Fixture-only test: no service reads or writes, no PHP execution.
    internal static int SelfTest()
    {
        var tmp=Path.Combine(Path.GetTempPath(),"sokna-identity-qa-"+Guid.NewGuid().ToString("N"));
        try{
            var root=Path.Combine(tmp,"SOKNA");var web=Path.Combine(root,"Web");Directory.CreateDirectory(Path.Combine(web,"public"));
            if(Markers(root,web).State!="new")return 41;
            const string cfg="<?php\ndeclare(strict_types=1);\nreturn array ('app'=>array ('data_dir'=>'D:/SOKNA/Data'), 'db'=>array ('pass'=>'qa-only'), 'installation'=>array ('id'=>'local-fixture'));";
            var c=Path.Combine(root,"config.php");var l=Path.Combine(root,"install.lock");var b=Path.Combine(web,".sokna-installation.json");
            var lockText="{\"format\":\"sokna-install-lock-v3\",\"installation_id\":\"local-fixture\"}";
            File.WriteAllText(c,cfg);if(Markers(root,web).State!="partial")return 42;
            File.WriteAllText(l,lockText);if(Markers(root,web).State!="existing")return 43;
            File.WriteAllText(Path.Combine(web,"VERSION.txt"),"test-version");
            foreach(var n in new[]{"public/index.php","public/login.php","bootstrap.php"})File.WriteAllText(Path.Combine(web,n),"fixture");
            File.WriteAllText(b,"{\"format\":\"sokna-local-installation-binding-v1\",\"installation_id\":\"local-fixture\",\"web_version\":\"test-version\"}");
            if(Markers(root,web).State!="installed")return 44;
            File.Move(c,Path.Combine(tmp,"config.php"));File.Move(l,Path.Combine(tmp,"install.lock"));
            if(Markers(root,web).State!="legacy"||File.Exists(c)||File.Exists(l))return 45;
            File.Move(Path.Combine(tmp,"config.php"),c);File.Move(Path.Combine(tmp,"install.lock"),l);
            File.WriteAllText(b,"{\"format\":\"sokna-local-installation-binding-v1\",\"installation_id\":\"wrong\",\"web_version\":\"test-version\"}");
            if(Markers(root,web).State!="inconsistent")return 46;
            File.Delete(c);if(Markers(root,web).State!="inconsistent")return 47;
            File.WriteAllText(c,"<?php file_put_contents('bad','bad'); return [];");if(Markers(root,web).State!="inconsistent")return 48;
            File.WriteAllText(c,cfg);File.WriteAllText(b,"{\"format\":\"sokna-local-installation-binding-v1\",\"installation_id\":\"local-fixture\",\"web_version\":\"old\"}");
            if(Markers(root,web).State!="existing")return 49;
            return 0;
        }finally{Directory.Delete(tmp,true);}
    }
}
