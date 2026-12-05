using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text.Json;

namespace Sokna.Prerequisites.Setup;

internal sealed partial class MainForm
{
    internal static InstallObservation VisualFixture(string state)
    {
        const string root=@"D:\SOKNA";
        bool fresh=state=="new",conflict=state=="path_conflict",recover=state=="recoverable";
        string real=conflict?@"E:\SOKNA":root;
        var a=new RegisteredService("SoknaApache",fresh||recover?"not_registered":"registered",fresh||recover?null:real+@"\Infrastructure\Apache\bin\httpd.exe",fresh||recover?null:real+@"\Infrastructure\Apache\conf\httpd.conf",fresh||recover?null:real,null);
        var m=new RegisteredService("SoknaMariaDB",fresh||recover?"not_registered":"registered",fresh||recover?null:real+@"\Infrastructure\MariaDB\bin\mysqld.exe",fresh||recover?null:real+@"\Data\MariaDB\my.ini",fresh||recover?null:real,null);
        var webState=fresh?"new":state=="partial"?"partial":"installed";
        var markers=new InstallMarkers(webState,!fresh,!fresh&&webState=="installed",!fresh,!fresh&&webState=="installed",webState=="installed",webState=="installed",false,fresh?null:real+@"\Data","3.0.0-qa-fixture",webState=="partial"?"identity_not_verified":null){LocalOrigin="http://127.0.0.1:18081/",DbEndpointStatus="loopback"};
        return new(root,fresh?null:real,a,m,fresh?null:real+@"\Web\public",fresh?null:18081,false,fresh?null:real+@"\Data\MariaDB",fresh?"missing":"present",markers,state,
            conflict?"مسیر انتخابی با سرویس ثبت‌شده تطبیق ندارد؛ مسیر شناسایی‌شده را انتخاب کنید.":recover?"داده موجود است؛ سرویس‌های ویندوز باید بازیابی شوند.":fresh?"زیرساخت موجود در مسیر انتخابی شناسایی نشد.":"زیرساخت موجود شناسایی شد؛ نصب جدید مجاز نیست.",
            !conflict,fresh,!fresh&&!conflict&&!recover,recover,!fresh&&!conflict&&!recover&&webState=="installed",null,false,fresh?"missing":"matches"){SavedPort=fresh?null:18081,OriginMatches=!fresh};
    }
    internal void VisualState(string state,int tab=0,bool busy=false)
    {
        var x=VisualFixture(state);if(state=="new")_apachePort.Value=18080;_refreshing=true;try{ApplyObservation(x,true);}finally{_refreshing=false;}
        if(state!="new")
        {
            foreach(var d in new[]{"php","apache","mariadb"}){_currentVersions[d].Text=CompactVersion(Artifact(d).Version);_componentHealth[d].Text=state=="recoverable"?"ثبت نشده":"در حال اجرا";_componentHealth[d].ForeColor=state=="recoverable"?SetupPalette.Warning:SetupPalette.Good;}
        }
        _tabs.SelectedIndex=tab;
        if(busy){_progress.Value=62;_progressText.Text="در حال دریافت فایل‌های تأییدشده — ۶۲٪";_run.Enabled=false;_cancel.Enabled=true;UpdateArtifactProgress("apache",62,"در حال دریافت — ۸٫۵ از ۱۳٫۸ MB");}
        else{_progress.Value=0;_progressText.Text="آماده";_cancel.Enabled=false;}
    }
    internal Form VisualPlan(bool recovery)=>BuildPlanDialog(recovery?OperationMode.Recover:OperationMode.Repair,VisualFixture(recovery?"recoverable":"existing"));
    internal Form VisualLan(bool blocked)=>BuildLanDialog(VisualFixture(blocked?"partial":"existing"),true);
    internal Form VisualResult(string kind)=>kind switch
    {
        "success"=>BuildNotice("زیرساخت آماده شد","تعمیر زیرساخت با حفظ داده و پورت انجام شد.\nLocal Web موجود حفظ شد. از آدرس محلی وارد سامانه شوید.",false),
        "support"=>BuildNotice("بسته پشتیبانی ساخته شد",@"C:\ProgramData\SOKNA\Prerequisites\Support\SOKNA-Prerequisites-Support-QA.zip"+"\nفقط اطلاعات تشخیصی مجاز؛ بدون رمز یا فایل پیکربندی.",false),
        _=>BuildNotice("مسیر نصب ناسازگار","سرویس ثبت‌شده به مسیر دیگری اشاره می‌کند. مسیر شناسایی‌شده را انتخاب کنید؛ نصب جدید انجام ندهید.",true)
    };
}

internal static class PrerequisiteVisualQa
{
    [DllImport("user32.dll")]private static extern bool ShowWindow(IntPtr hwnd,int cmd);
    [DllImport("user32.dll")]private static extern bool UpdateWindow(IntPtr hwnd);
    private static IEnumerable<Control> Desc(Control root){foreach(Control c in root.Controls){yield return c;foreach(var n in Desc(c))yield return n;}}
    private static void NativePaintReady(Form form)
    {
        form.Show();_ = form.Handle;ShowWindow(form.Handle,4);UpdateWindow(form.Handle);
        foreach(var c in Desc(form).Reverse().ToArray())c.PerformLayout();
        form.PerformLayout();form.Invalidate(true);form.Update();Application.DoEvents();Thread.Sleep(60);
    }
    private static IEnumerable<string> Audit(Control root)
    {
        foreach(var c in Desc(root).Where(c=>c.Visible))
        {
            if(c.Parent!=null&&c.Parent is not TabControl&&c.Parent is not ScrollableControl{AutoScroll:true}&&
              (c.Left< -2||c.Top< -2||c.Right>c.Parent.ClientSize.Width+2||c.Bottom>c.Parent.ClientSize.Height+2))
                yield return $"overflow:{c.GetType().Name}:{c.Text}:{c.Bounds}:parent={c.Parent.ClientSize}";
            if(c is Button or CheckBox or RadioButton or TextBox or Label && (c.ClientSize.Width<=2||c.ClientSize.Height<=2))
                yield return $"collapsed:{c.GetType().Name}:{c.Text}";
            if(c is Button b&&(b.ClientSize.Width+4<b.PreferredSize.Width||b.ClientSize.Height+4<b.PreferredSize.Height))
                yield return $"button-clipped:{b.Text}:{b.ClientSize}:{b.PreferredSize}";
            if(c is Label l&&!l.AutoSize&&!l.AutoEllipsis&&l.PreferredSize.Height>l.ClientSize.Height+4)
                yield return $"label-clipped:{l.Text}";
        }
        foreach(var parent in Desc(root).Prepend(root))
        {
            var children=parent.Controls.Cast<Control>().Where(c=>c.Visible&&(c is Button or Label or TextBox or CheckBox or RadioButton or NumericUpDown or ComboBox)).ToArray();
            for(int i=0;i<children.Length;i++)for(int j=i+1;j<children.Length;j++){
                var intersection=Rectangle.Intersect(children[i].Bounds,children[j].Bounds);
                if(intersection.Width>3&&intersection.Height>3)yield return $"overlap:{children[i].Text}:{children[j].Text}";
            }
        }
    }
    private static object Capture(Form form,string output,string label)
    {
        form.StartPosition=FormStartPosition.Manual;form.Location=new Point(8,8);
        NativePaintReady(form);
        var errors=Audit(form).ToArray();
        using var img=new Bitmap(Math.Max(1,form.Width),Math.Max(1,form.Height),PixelFormat.Format32bppArgb);
        form.DrawToBitmap(img,new Rectangle(Point.Empty,form.Size));
        var file=label+".png";img.Save(Path.Combine(output,file),ImageFormat.Png);
        ShowWindow(form.Handle,0);
        return new{label,file,width=form.ClientSize.Width,height=form.ClientSize.Height,dpi=form.DeviceDpi,image_width=img.Width,image_height=img.Height,errors};
    }
    internal static int Run(string output)
    {
        if(Environment.GetEnvironmentVariable("GITHUB_ACTIONS")!="true")return 71;
        Directory.CreateDirectory(output);var rows=new List<object>();
        try
        {
            foreach(var size in new[]{new Size(960,600),new Size(1100,660),new Size(1280,720)})
            {
                using var f=new MainForm(true){ClientSize=size};f.VisualState("existing");
                rows.Add(Capture(f,output,$"existing-{size.Width}x{size.Height}"));
                if(size.Width==1100)
                {
                    f.VisualState("new");rows.Add(Capture(f,output,"new-install"));
                    f.VisualState("recoverable");rows.Add(Capture(f,output,"recovery"));
                    f.VisualState("path_conflict");rows.Add(Capture(f,output,"path-conflict"));
                    f.VisualState("existing",1,true);rows.Add(Capture(f,output,"dependencies-progress"));
                    f.VisualState("existing",2);rows.Add(Capture(f,output,"diagnostics"));
                    using(var p=f.VisualPlan(false))rows.Add(Capture(p,output,"repair-plan"));
                    using(var p=f.VisualPlan(true))rows.Add(Capture(p,output,"recovery-plan"));
                    using(var p=f.VisualLan(false))rows.Add(Capture(p,output,"lan-ready"));
                    using(var p=f.VisualLan(true))rows.Add(Capture(p,output,"lan-blocked"));
                    foreach(var kind in new[]{"success","failure","support"})using(var p=f.VisualResult(kind))rows.Add(Capture(p,output,kind));
                }
            }
            var json=JsonSerializer.SerializeToElement(rows);
            bool pass=json.EnumerateArray().All(r=>r.GetProperty("errors").GetArrayLength()==0);
            File.WriteAllText(Path.Combine(output,"visual-receipt.json"),JsonSerializer.Serialize(new{status=pass?"PASS_NATIVE_LAYOUT_FIXTURES":"FAIL_LAYOUT",scope="REAL_COMPILED_WINFORMS_SYNTHETIC_STATE_ONLY",version=Application.ProductVersion,production_authorized=false,lan_native_tested=false,cases=rows},new JsonSerializerOptions{WriteIndented=true}));
            return pass?0:72;
        }catch(Exception ex){File.WriteAllText(Path.Combine(output,"visual-error.txt"),ex.ToString());return 73;}
    }
}
