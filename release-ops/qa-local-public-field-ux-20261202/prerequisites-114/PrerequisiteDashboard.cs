using System.Diagnostics;
namespace Sokna.Prerequisites.Setup;

internal static class SetupPalette
{
    internal static readonly Color Canvas = Color.FromArgb(247, 246, 243);
    internal static readonly Color Surface = Color.White;
    internal static readonly Color Brand = Color.FromArgb(20, 91, 84);
    internal static readonly Color BrandDark = Color.FromArgb(12, 67, 62);
    internal static readonly Color BrandSoft = Color.FromArgb(234, 245, 242);
    internal static readonly Color Text = Color.FromArgb(33, 42, 41);
    internal static readonly Color Muted = Color.FromArgb(99, 108, 106);
    internal static readonly Color Border = Color.FromArgb(216, 222, 220);
    internal static readonly Color Good = Color.FromArgb(35, 116, 77);
    internal static readonly Color Warning = Color.FromArgb(158, 96, 10);
    internal static readonly Color Danger = Color.FromArgb(164, 53, 53);
    internal static readonly Color DangerSoft = Color.FromArgb(255, 245, 245);

    internal static Font Font(float size, FontStyle style = FontStyle.Regular)
    {
        var preferred = FontFamily.Families.FirstOrDefault(x => x.Name.Equals("Vazirmatn", StringComparison.OrdinalIgnoreCase))
            ?? FontFamily.Families.FirstOrDefault(x => x.Name.Equals("Vazir", StringComparison.OrdinalIgnoreCase));
        return new Font(preferred ?? new FontFamily("Segoe UI"), size, style, GraphicsUnit.Point);
    }
}


// Shared palette copied verbatim from the active Windows Services reference
// 3466686ee6ba21cb5851d23a5e4c748baa4c600f, namespace only changed.
internal sealed partial class MainForm
{
    private InstallObservation? _observed;
    private readonly bool _visualTest;
    private bool _refreshing;
    private bool _busy;
    private string _lastResult="هنوز عملیاتی اجرا نشده است.";
    private readonly TabControl _tabs=new(){Dock=DockStyle.Fill};
    private readonly Label _installStatus=new(){Dock=DockStyle.Fill,AutoEllipsis=true};
    private readonly Label _installReason=new(){Dock=DockStyle.Fill,AutoEllipsis=true};
    private readonly Label _webStatus=new(){Dock=DockStyle.Fill,AutoEllipsis=true};
    private readonly Label _lanStatus=new(){Dock=DockStyle.Fill,AutoEllipsis=true};
    private readonly Button _useDetectedRoot=new(){Text="مسیر واقعی",AutoSize=true};
    private readonly TextBox _localAddress=new(){ReadOnly=true,Dock=DockStyle.Fill,RightToLeft=RightToLeft.No};
    private readonly Dictionary<string,Label> _currentVersions=new();
    private readonly Dictionary<string,Label> _componentHealth=new();
    private readonly ToolTip _detailsTip=new(){AutoPopDelay=20000};
    private static string CompactVersion(string s)=>s.Length>16?s.Split('-')[0]:s;
    private readonly Panel _passwordPanel=new(){Dock=DockStyle.Fill,Visible=false};
    private readonly Label _footerTime=new(){AutoSize=true,ForeColor=SetupPalette.Muted};
    private static string ShortVersion=>Application.ProductVersion.Split('+')[0];
    private static string BuildIdentity=>ShortVersion+" · "+(System.Reflection.Assembly.GetExecutingAssembly().GetCustomAttributes(typeof(System.Reflection.AssemblyMetadataAttribute),false).OfType<System.Reflection.AssemblyMetadataAttribute>().FirstOrDefault(a=>a.Key=="SoknaSourceCommit")?.Value??"unknown");
    private static Label Caption(string text,bool bold=false, bool technical=false)=>new(){Text=text,AutoSize=false,Dock=DockStyle.Fill,TextAlign=technical?ContentAlignment.MiddleLeft:ContentAlignment.MiddleRight,RightToLeft=technical?RightToLeft.No:RightToLeft.Yes,AutoEllipsis=true,Font=SetupPalette.Font(bold?10.3f:9.2f,bold?FontStyle.Bold:FontStyle.Regular),ForeColor=bold?SetupPalette.BrandDark:SetupPalette.Muted,Margin=new Padding(3)};
    private static Panel Card(Control body)=>new(){Dock=DockStyle.Fill,BackColor=SetupPalette.Surface,BorderStyle=BorderStyle.FixedSingle,Padding=new Padding(12),Margin=new Padding(4),Controls={body}};
    private static TableLayoutPanel Table(int cols,int rows)=>new(){Dock=DockStyle.Fill,ColumnCount=cols,RowCount=rows,Margin=Padding.Empty,RightToLeft=RightToLeft.No,BackColor=SetupPalette.Surface};
    private static FlowLayoutPanel Flow(params Control[] cs)
    {
        var f=new FlowLayoutPanel{Dock=DockStyle.Fill,AutoSize=true,FlowDirection=FlowDirection.RightToLeft,WrapContents=true,RightToLeft=RightToLeft.No,Margin=Padding.Empty,Padding=Padding.Empty};
        foreach(var c in cs){c.Margin=new Padding(4,3,4,3);f.Controls.Add(c);}return f;
    }
    private static void StyleButton(Button b,bool primary=false)
    {
        b.AutoSize=true;b.MinimumSize=new Size(primary?116:86,34);b.Padding=new Padding(8,3,8,3);b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=primary?0:1;b.FlatAppearance.BorderColor=SetupPalette.Border;b.BackColor=primary?SetupPalette.Brand:SetupPalette.Surface;b.ForeColor=primary?Color.White:SetupPalette.BrandDark;b.Font=SetupPalette.Font(9f,FontStyle.Bold);b.Cursor=Cursors.Hand;
    }
    private static IEnumerable<Control> Desc(Control root)
    {foreach(Control c in root.Controls){yield return c;foreach(var n in Desc(c))yield return n;}}
    private static void StyleTree(Control root)
    {
        foreach(var c in Desc(root))
        {
            if(c is Button b)StyleButton(b,b.Text is "شروع" or "اعمال تنظیم شبکه" or "اجرای عملیات");
            else if(c is GroupBox){c.BackColor=SetupPalette.Surface;c.ForeColor=SetupPalette.BrandDark;}
            else if(c is TextBox or RichTextBox){c.BackColor=SetupPalette.Surface;c.ForeColor=SetupPalette.Text;}
            else if(c is TabPage){c.BackColor=SetupPalette.Canvas;}
        }
    }

    private Control BuildDashboard()
    {
        var root=Table(1,4);root.BackColor=SetupPalette.Canvas;root.Padding=new Padding(16,12,16,10);
        root.RowStyles.Add(new RowStyle(SizeType.Absolute,84));root.RowStyles.Add(new RowStyle(SizeType.Percent,100));root.RowStyles.Add(new RowStyle(SizeType.Absolute,42));root.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
        var head=Table(2,1);head.BackColor=SetupPalette.Brand;head.Padding=new Padding(16,8,16,8);head.Margin=new Padding(0,0,0,8);head.RowStyles.Add(new RowStyle(SizeType.Percent,100));head.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,226));head.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        var badge=Caption("Prerequisites "+ShortVersion,true,true);badge.ForeColor=SetupPalette.BrandDark;badge.BackColor=Color.White;badge.TextAlign=ContentAlignment.MiddleCenter;badge.Dock=DockStyle.Fill;badge.AutoSize=false;badge.Margin=new Padding(6,12,12,12);badge.Padding=new Padding(4);head.Controls.Add(badge,0,0);
        var titles=Table(1,2);titles.AutoSize=false;titles.BackColor=SetupPalette.Brand;titles.RowStyles.Add(new RowStyle(SizeType.Percent,58));titles.RowStyles.Add(new RowStyle(SizeType.Percent,42));
        var title=Caption("زیرساخت سامانه سکنا",true);title.ForeColor=Color.White;title.Font=SetupPalette.Font(16f,FontStyle.Bold);title.RightToLeft=RightToLeft.No;title.TextAlign=ContentAlignment.MiddleRight;
        var sub=Caption("نصب، وضعیت، تعمیر و دسترسی شبکه داخلی");sub.ForeColor=Color.FromArgb(221,239,236);sub.RightToLeft=RightToLeft.No;sub.TextAlign=ContentAlignment.MiddleRight;titles.Controls.Add(title,0,0);titles.Controls.Add(sub,0,1);head.Controls.Add(titles,1,0);root.Controls.Add(head,0,0);
        _tabs.RightToLeft=RightToLeft.Yes;_tabs.RightToLeftLayout=true;_tabs.Font=SetupPalette.Font(9.4f,FontStyle.Bold);
        var overview=new TabPage("وضعیت و عملیات"){Padding=new Padding(4)};
        var sources=new TabPage("فایل‌های پیش‌نیاز"){Padding=new Padding(8)};
        var details=new TabPage("جزئیات و عیب‌یابی"){Padding=new Padding(8)};
        _tabs.TabPages.AddRange([overview,sources,details]);root.Controls.Add(_tabs,0,1);
        var body=Table(2,1);body.BackColor=SetupPalette.Canvas;body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,52));body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,48));
        body.Controls.Add(Card(BuildOperationCard()),0,0);body.Controls.Add(Card(BuildStatusCard()),1,0);overview.Controls.Add(body);
        var sourceScroll=new Panel{Dock=DockStyle.Fill,AutoScroll=true,BackColor=SetupPalette.Canvas};
        sourceScroll.Controls.Add(BuildArtifactSourcesBox());sources.Controls.Add(sourceScroll);
        var diagnostic=Table(1,3);diagnostic.RowStyles.Add(new RowStyle(SizeType.Absolute,40));diagnostic.RowStyles.Add(new RowStyle(SizeType.Percent,100));diagnostic.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
        var build=Caption("هویت ساخت: "+BuildIdentity,false,true);build.AutoEllipsis=true;
        diagnostic.Controls.Add(build,0,0);_status.BorderStyle=BorderStyle.FixedSingle;_status.Font=SetupPalette.Font(9.3f);_status.RightToLeft=RightToLeft.Yes;diagnostic.Controls.Add(_status,0,1);
        diagnostic.Controls.Add(Flow(_logs,_support),0,2);details.Controls.Add(diagnostic);
        var progress=Table(2,1);progress.BackColor=SetupPalette.Canvas;progress.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,28));progress.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,72));
        _progress.Height=18;_progress.Dock=DockStyle.Fill;_progress.Margin=new Padding(8,11,8,11);_progressText.AutoSize=false;_progressText.AutoEllipsis=true;_progressText.ForeColor=SetupPalette.Muted;progress.Controls.Add(_progress,0,0);progress.Controls.Add(_progressText,1,0);root.Controls.Add(progress,0,2);
        var footer=Table(2,1);footer.BackColor=SetupPalette.Canvas;footer.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,60));footer.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,40));footer.Controls.Add(Flow(_run,_analyze,_cancel),0,0);footer.Controls.Add(_footerTime,1,0);_footerTime.Dock=DockStyle.Fill;_footerTime.TextAlign=ContentAlignment.MiddleRight;root.Controls.Add(footer,0,3);
        StyleTree(root);StyleButton(_run,true);return root;
    }

    private Control BuildOperationCard()
    {
        var t=Table(1,9);
        foreach(int h in new[]{26,24,42,42,34,32,28})t.RowStyles.Add(new RowStyle(SizeType.Absolute,h));
        t.RowStyles.Add(new RowStyle(SizeType.Percent,100));t.RowStyles.Add(new RowStyle(SizeType.Absolute,40));
        t.Controls.Add(Caption("مسیر و برنامه عملیات",true),0,0);
        t.Controls.Add(Caption("پوشه اصلی سامانه (زیرساخت، Web و داده)"),0,1);
        var path=Table(2,1);path.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,112));path.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));_root.RightToLeft=RightToLeft.No;_root.TextAlign=HorizontalAlignment.Left;_root.Dock=DockStyle.Fill;_root.Margin=new Padding(4,6,4,4);path.Controls.Add(_browse,0,0);path.Controls.Add(_root,1,0);t.Controls.Add(path,0,2);
        var port=Table(3,1);port.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,154));port.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));port.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,94));port.Controls.Add(_useDetectedRoot,0,0);_apachePort.RightToLeft=RightToLeft.No;_apachePort.Dock=DockStyle.Fill;_apachePort.Margin=new Padding(8,6,8,4);port.Controls.Add(_apachePort,1,0);port.Controls.Add(Caption("پورت Apache"),2,0);t.Controls.Add(port,0,3);
        var modes=Flow(_install,_repair,_recover);t.Controls.Add(modes,0,4);t.SetRowSpan(modes,2);
        _modeHelp.AutoSize=false;_modeHelp.Padding=Padding.Empty;_modeHelp.AutoEllipsis=true;_modeHelp.ForeColor=SetupPalette.Muted;t.Controls.Add(_modeHelp,0,6);
        var pw=Table(2,3);pw.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));pw.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,126));pw.RowStyles.Add(new RowStyle(SizeType.Absolute,30));pw.RowStyles.Add(new RowStyle(SizeType.Absolute,30));pw.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        foreach(var p in new[]{_password,_password2}){p.Dock=DockStyle.Fill;p.RightToLeft=RightToLeft.No;}
        pw.Controls.Add(_password,0,0);pw.Controls.Add(Caption("رمز مدیر MariaDB"),1,0);pw.Controls.Add(_password2,0,1);pw.Controls.Add(Caption("تکرار رمز"),1,1);pw.Controls.Add(_showPassword,0,2);_passwordPanel.Controls.Add(pw);t.Controls.Add(_passwordPanel,0,7);
        var hint=Caption("نصب یا تعمیر فقط پس از بررسی مسیر و تأیید برنامه عملیات.");hint.ForeColor=SetupPalette.Muted;t.Controls.Add(hint,0,8);
        _useDetectedRoot.Click+=(_,_)=>{if(_observed?.DetectedRoot is { } p){_root.Text=p;RefreshInspection(true);}};
        return t;
    }

    private Control BuildStatusCard()
    {
        var t=Table(1,8);int[] heights=[26,34,44,28,34,124,32,38];
        for(int i=0;i<heights.Length;i++)t.RowStyles.Add(new RowStyle(i==2?SizeType.Percent:SizeType.Absolute,i==2?100:heights[i]));
        t.Controls.Add(Caption("وضعیت نصب شناسایی‌شده",true),0,0);
        _installStatus.Font=SetupPalette.Font(12f,FontStyle.Bold);_installStatus.TextAlign=ContentAlignment.MiddleRight;t.Controls.Add(_installStatus,0,1);
        _installReason.ForeColor=SetupPalette.Muted;_installReason.TextAlign=ContentAlignment.TopRight;t.Controls.Add(_installReason,0,2);
        _webStatus.TextAlign=ContentAlignment.MiddleRight;_webStatus.Font=SetupPalette.Font(9.5f,FontStyle.Bold);t.Controls.Add(_webStatus,0,3);
        _localAddress.Margin=new Padding(2,5,2,5);t.Controls.Add(_localAddress,0,4);
        var grid=Table(4,4);grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,26));grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,24));grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,24));grid.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,26));
        for(int i=0;i<4;i++)grid.RowStyles.Add(new RowStyle(SizeType.Percent,25));
        string[] labels=["وضعیت","نسخه هدف","نسخه فعلی","جزء"];for(int c=0;c<4;c++)grid.Controls.Add(Caption(labels[c],true),c,0);
        int row=1;
        foreach(var dep in new[]{"php","apache","mariadb"})
        {
            var health=Caption("بررسی نشده");var current=Caption("—",false,true);_componentHealth[dep]=health;_currentVersions[dep]=current;
            grid.Controls.Add(health,0,row);var target=Caption(CompactVersion(Artifact(dep).Version),false,true);_detailsTip.SetToolTip(target,Artifact(dep).Version);grid.Controls.Add(target,1,row);grid.Controls.Add(current,2,row);grid.Controls.Add(Caption(DependencyDisplayName(dep),true),3,row);row++;
        }
        t.Controls.Add(grid,0,5);_lanStatus.TextAlign=ContentAlignment.MiddleRight;t.Controls.Add(_lanStatus,0,6);t.Controls.Add(Flow(_lan),0,7);
        return t;
    }

    private static string InstallLabel(string state)=>state switch{"new"=>"آماده نصب جدید","existing"=>"زیرساخت موجود","recoverable"=>"آماده بازیابی","path_conflict"=>"مسیر ناسازگار","review"=>"نیازمند بررسی",_=>"نامشخص"};
    private void RefreshInspection(bool chooseMode)
    {
        if(_refreshing||_visualTest)return;
        try{_refreshing=true;ApplyObservation(PrerequisiteInspection.Inspect(RootPath()),chooseMode);}
        catch{_observed=null;_installStatus.Text="مسیر یا وضعیت نامشخص";_installReason.Text="مسیر را بررسی کنید؛ عملیات تغییر غیرفعال است.";_run.Enabled=false;_install.Enabled=_repair.Enabled=_recover.Enabled=false;}
        finally{_refreshing=false;}
    }
    private void ApplyObservation(InstallObservation x,bool chooseMode)
    {
        _observed=x;
        _installStatus.Text=InstallLabel(x.State);_installStatus.ForeColor=x.State is "new" or "existing" or "recoverable"?SetupPalette.BrandDark:SetupPalette.Warning;
        _installReason.Text=x.Reason;
        _webStatus.Text="وب محلی: "+PrerequisiteInspection.WebLabel(x.Web.State);
        _webStatus.ForeColor=x.Web.State=="installed"?SetupPalette.Good:SetupPalette.Muted;
        if((x.ActualPort??x.SavedPort) is int port&&port>=_apachePort.Minimum&&port<=_apachePort.Maximum)_apachePort.Value=port;
        _localAddress.Text=x.ActualPort!=null?$"http://127.0.0.1:{x.ActualPort}/":x.SavedPort!=null?$"http://127.0.0.1:{x.SavedPort}/ (ثبت‌شده)":x.CanInstall?LocalWebUrl():"آدرس احراز نشد";
        _lanStatus.Text=x.Wildcard==true?"شبکه: تنظیم شنونده فعال؛ اتصال نیازمند بررسی":x.CanEnableLan?"شبکه: خاموش؛ آماده تنظیم":"شبکه: "+(x.Wildcard==false?"خاموش":"نیازمند بررسی");
        _lanStatus.ForeColor=x.CanEnableLan?SetupPalette.BrandDark:SetupPalette.Warning;
        _useDetectedRoot.Enabled=!_busy&&x.DetectedRoot!=null&&!PrerequisiteInspection.Same(x.DetectedRoot,x.SelectedRoot);
        _install.Enabled=!_busy&&x.CanInstall;_repair.Enabled=!_busy&&x.CanRepair;_recover.Enabled=!_busy&&x.CanRecover;
        _apachePort.Enabled=!_busy&&x.CanInstall;
        if(chooseMode||!ModeAllowed(SelectedMode(),x))
        {
            _install.Checked=x.CanInstall;_repair.Checked=x.CanRepair;_recover.Checked=x.CanRecover;
        }
        _run.Enabled=!_busy&&ModeAllowed(SelectedMode(),x);
        _passwordPanel.Visible=x.CanInstall&&_install.Checked;
        foreach(var dep in new[]{"php","apache","mariadb"})
        {
            var exe=dep=="php"?Path.Combine(x.SelectedRoot,"Infrastructure","PHP","php.exe"):dep=="apache"?x.Apache.Executable:x.Maria.Executable;
            if(exe!=null&&File.Exists(exe))
            {
                try{var full=FileVersionInfo.GetVersionInfo(exe).FileVersion??"نامشخص";_currentVersions[dep].Text=CompactVersion(full);_detailsTip.SetToolTip(_currentVersions[dep],full);}catch{_currentVersions[dep].Text="نامشخص";}
                _componentHealth[dep].Text="فایل موجود؛ بررسی نشده";
            }
            else{_currentVersions[dep].Text="—";_componentHealth[dep].Text="پیدا نشد / نامشخص";}
        }
        _footerTime.Text="آخرین بررسی: "+Sokna.Shared.IranPresentation.Display(DateTimeOffset.UtcNow);
        _status.Text=ObservedDetails(x)+"\n\nنسخه‌های هدف: "+string.Join(" | ",new[]{"php","apache","mariadb"}.Select(d=>d+": "+Artifact(d).Version));
        RefreshModeHelp();
    }
    private static bool ModeAllowed(OperationMode mode,InstallObservation x)=>mode switch{OperationMode.Install=>x.CanInstall,OperationMode.Repair=>x.CanRepair,_=>x.CanRecover};
    private string ObservedDetails(InstallObservation x)=>$"مسیر انتخابی: {Technical(x.SelectedRoot)}\nمسیر شناسایی‌شده: {Technical(x.DetectedRoot??"نامشخص")}\nوضعیت: {InstallLabel(x.State)}\n{ x.Reason }\nApache: {Technical(x.Apache.Executable??"نامشخص")}\nپیکربندی: {Technical(x.Apache.Config??"نامشخص")}\nDocumentRoot: {Technical(x.DocumentRoot??"نامشخص")}\nپورت واقعی تنظیم‌شده: {x.ActualPort?.ToString()??"نامشخص"}\nMariaDB: {Technical(x.Maria.Executable??"نامشخص")}\nData: {Technical(x.ActualData??"نامشخص")}\nتشخیص داده: {x.DataStatus}\nWeb: {PrerequisiteInspection.WebLabel(x.Web.State)} / {x.Web.Error??"OK"}\nMarker: config={x.Web.ConfigPresent}, lock={x.Web.LockPresent}, binding={x.Web.BindingPresent}, valid={x.Web.BindingValid}, current={x.Web.BindingCurrent}\nLAN: {PrerequisiteInspection.LanReason(x)}\n{_lastResult}";

    private Form BuildPlanDialog(OperationMode mode,InstallObservation x)
    {
        var f=new Form{Text="برنامه عملیات زیرساخت",ClientSize=new Size(650,350),MinimumSize=new Size(600,340),StartPosition=FormStartPosition.CenterParent,Font=SetupPalette.Font(9.5f),BackColor=SetupPalette.Canvas,ForeColor=SetupPalette.Text,RightToLeft=RightToLeft.Yes,RightToLeftLayout=false,AutoScaleMode=AutoScaleMode.Dpi,ShowInTaskbar=false};
        var t=Table(1,4);t.Padding=new Padding(20);t.BackColor=SetupPalette.Canvas;t.RowStyles.Add(new RowStyle(SizeType.Absolute,38));t.RowStyles.Add(new RowStyle(SizeType.Absolute,72));t.RowStyles.Add(new RowStyle(SizeType.Percent,100));t.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
        var title=Caption(mode==OperationMode.Install?"نصب زیرساخت جدید":mode==OperationMode.Repair?"تعمیر زیرساخت موجود":"بازیابی زیرساخت",true);title.Font=SetupPalette.Font(16f,FontStyle.Bold);t.Controls.Add(title,0,0);
        var path=Caption("مسیر و آدرس:\n"+Technical(x.SelectedRoot)+"\n"+Technical(LocalWebUrl()));path.AutoEllipsis=false;t.Controls.Add(path,0,1);
        var box=new RichTextBox{Dock=DockStyle.Fill,ReadOnly=true,BorderStyle=BorderStyle.FixedSingle,RightToLeft=RightToLeft.Yes,Text=mode==OperationMode.Install?"PHP، Apache و MariaDB از فایل‌های معتبر آماده می‌شوند. Local Web و حساب‌های کاربردی در این مرحله نصب نمی‌شوند.": "فایل‌ها و سرویس‌های زیرساخت بررسی و در صورت نیاز ترمیم می‌شوند. داده MariaDB و حساب‌ها دوباره ایجاد نمی‌شوند. پورت نصب فعلی حفظ می‌شود. در صورت نیاز سرویس‌ها موقتاً متوقف می‌شوند."};
        t.Controls.Add(box,0,2);var proceed=new Button{Text="اجرای عملیات",DialogResult=DialogResult.OK,Enabled=ModeAllowed(mode,x)};var cancel=new Button{Text="انصراف",DialogResult=DialogResult.Cancel};t.Controls.Add(Flow(proceed,cancel),0,3);f.Controls.Add(t);StyleTree(f);f.AcceptButton=proceed;f.CancelButton=cancel;return f;
    }

    private Form BuildLanDialog(InstallObservation x,bool preview)
    {
        bool canEnable=x.CanEnableLan;
        bool canDisable=x.StandardLayout&&x.ActualPort!=null&&x.Apache.Status=="registered"&&x.Wildcard==true&&x.LanEnabled!=null;
        var f=new Form{Text="مدیریت دسترسی شبکه داخلی",ClientSize=new Size(740,460),MinimumSize=new Size(660,440),StartPosition=FormStartPosition.CenterParent,Font=SetupPalette.Font(9.5f),BackColor=SetupPalette.Canvas,ForeColor=SetupPalette.Text,RightToLeft=RightToLeft.Yes,RightToLeftLayout=false,AutoScaleMode=AutoScaleMode.Dpi,ShowInTaskbar=false};
        var t=Table(1,9);t.Padding=new Padding(20);t.BackColor=SetupPalette.Canvas;
        foreach(int h in new[]{38,52,24,34,24,38,34})t.RowStyles.Add(new RowStyle(SizeType.Absolute,h));
        t.RowStyles.Add(new RowStyle(SizeType.Percent,100));t.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
        var heading=Caption("دسترسی شبکه داخلی",true);heading.Font=SetupPalette.Font(16f,FontStyle.Bold);t.Controls.Add(heading,0,0);
        var status=Caption(PrerequisiteInspection.LanReason(x));status.AutoEllipsis=false;status.ForeColor=canEnable?SetupPalette.Good:SetupPalette.Warning;status.TextAlign=ContentAlignment.TopRight;t.Controls.Add(status,0,1);
        t.Controls.Add(Caption("آدرس روی خود کامپیوتر",true),0,2);
        var local=new TextBox{ReadOnly=true,Dock=DockStyle.Fill,RightToLeft=RightToLeft.No,Text=x.ActualPort is int port?$"http://127.0.0.1:{port}/":"آدرس احراز نشد"};local.Margin=new Padding(4);t.Controls.Add(local,0,3);
        t.Controls.Add(Caption("آدرس دستگاه‌های شبکه (پیش‌نمایش، نه تأیید اتصال)",true),0,4);
        var addrRow=Table(2,1);addrRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,100));addrRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        var addresses=new ComboBox{Dock=DockStyle.Fill,RightToLeft=RightToLeft.No,DropDownStyle=ComboBoxStyle.DropDownList,Margin=new Padding(4,6,4,4)};
        var copy=new Button{Text="کپی آدرس",Enabled=false};addrRow.Controls.Add(copy,0,0);addrRow.Controls.Add(addresses,1,0);t.Controls.Add(addrRow,0,5);
        var row=Table(2,1);row.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,42));row.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,58));
        var enabled=new CheckBox{Text="اجازه دسترسی از شبکه خصوصی",AutoSize=true,Checked=x.Wildcard==true&&x.LanEnabled==true,Enabled=canEnable||canDisable,Anchor=AnchorStyles.Right};
        var network=new TextBox{Dock=DockStyle.Fill,RightToLeft=RightToLeft.No,Text=x.LanNetwork??(preview?"10.23.40.0/24":LanAccess.SuggestedNetwork()),Margin=new Padding(4,6,4,4)};
        row.Controls.Add(network,0,0);row.Controls.Add(enabled,1,0);t.Controls.Add(row,0,6);
        var hint=new RichTextBox{Dock=DockStyle.Fill,ReadOnly=true,BorderStyle=BorderStyle.None,BackColor=SetupPalette.Canvas,ForeColor=SetupPalette.Muted,RightToLeft=RightToLeft.Yes,Text="شبکه مجاز را به شکل IPv4/CIDR وارد کنید. پورت نصب فعلی ثابت می‌ماند. تغییر IP در همان زیرشبکه نیاز به نصب مجدد ندارد.\nاین مسیر HTTP رمزنگاری نشده است؛ فقط برای شبکه خصوصی مورداعتماد. فایروال، Setup، API داخلی و HTTPS کارکنان کنترل‌های مستقل دارند."};t.Controls.Add(hint,0,7);
        var apply=new Button{Text="اعمال تنظیم شبکه"};var close=new Button{Text="بستن",DialogResult=DialogResult.Cancel};
        void RefreshAddresses(){
            network.Enabled=canEnable&&enabled.Checked;
            apply.Enabled=enabled.Checked?canEnable:canEnable||canDisable;
            addresses.Items.Clear();copy.Enabled=false;
            try{
                if(x.ActualPort is int p&&enabled.Checked){
                    var validated=LanAccess.Validate(new LanPolicy(true,network.Text.Trim()));
                    var ips=preview?new[]{"10.23.40.8"}:LanAccess.Addresses(validated.Network);
                    foreach(var ip in ips)addresses.Items.Add($"http://{ip}:{p}/");
                }
            }catch{}
            if(addresses.Items.Count>0){addresses.SelectedIndex=0;copy.Enabled=!preview;}
        }
        enabled.CheckedChanged+=(_,_)=>RefreshAddresses();network.TextChanged+=(_,_)=>RefreshAddresses();
        copy.Click+=(_,_)=>{if(addresses.SelectedItem is string value)Clipboard.SetText(value);};
        apply.Click+=(_,_)=>
        {
            if(preview)return;
            try{
                apply.Enabled=close.Enabled=false;f.UseWaitCursor=true;
                var requested=LanAccess.Validate(new LanPolicy(enabled.Checked,network.Text.Trim()));
                var current=PrerequisiteInspection.Inspect(RootPath());
                if(!current.StandardLayout||current.ActualPort!=x.ActualPort)throw new InvalidOperationException("مسیر یا پورت پس از بررسی تغییر کرده است؛ دوباره بررسی کنید.");
                if(requested.Enabled&&!current.CanEnableLan)throw new InvalidOperationException(PrerequisiteInspection.LanReason(current));
                using var guard=LanAccess.Lock(InfraPath());
                ApplyLanPolicy(requested,true);
                f.DialogResult=DialogResult.OK;f.Close();
            }catch(Exception ex){_lastResult="تغییر شبکه ناموفق؛ "+ex.GetType().Name;Log("LAN apply failed: "+ex);using var error=BuildNotice("تغییر شبکه انجام نشد",ex.Message,true);error.ShowDialog(f);}
            finally{close.Enabled=true;f.UseWaitCursor=false;if(!f.IsDisposed)RefreshAddresses();}
        };
        t.Controls.Add(Flow(apply,close),0,8);f.Controls.Add(t);StyleTree(f);f.CancelButton=close;RefreshAddresses();return f;
    }

    private Form BuildNotice(string title,string message,bool isError)
    {
        var f=new Form{Text=isError?"عملیات کامل نشد":"نتیجه عملیات",ClientSize=new Size(660,330),MinimumSize=new Size(580,310),StartPosition=FormStartPosition.CenterParent,Font=SetupPalette.Font(9.5f),BackColor=SetupPalette.Canvas,ForeColor=SetupPalette.Text,RightToLeft=RightToLeft.Yes,RightToLeftLayout=false,AutoScaleMode=AutoScaleMode.Dpi,ShowInTaskbar=false,Icon=Icon};
        var t=Table(1,3);t.BackColor=SetupPalette.Canvas;t.Padding=new Padding(20);t.RowStyles.Add(new RowStyle(SizeType.Absolute,44));t.RowStyles.Add(new RowStyle(SizeType.Percent,100));t.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
        var h=Caption(title,true);h.ForeColor=isError?SetupPalette.Danger:SetupPalette.Good;h.Font=SetupPalette.Font(15f,FontStyle.Bold);t.Controls.Add(h,0,0);
        var msg=new TextBox{Dock=DockStyle.Fill,Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,TextAlign=HorizontalAlignment.Right,BorderStyle=BorderStyle.FixedSingle,RightToLeft=RightToLeft.Yes,BackColor=SetupPalette.Surface,ForeColor=SetupPalette.Text};t.Controls.Add(msg,0,1);msg.Text=message;
        var ok=new Button{Text="بستن",DialogResult=DialogResult.OK};StyleButton(ok,true);t.Controls.Add(Flow(ok),0,2);f.Controls.Add(t);f.AcceptButton=ok;f.CancelButton=ok;return f;
    }
}
