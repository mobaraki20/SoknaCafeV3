using System.Text;
using System.Text.RegularExpressions;

namespace Sokna.Prerequisites.Setup;

// The existing Maintenance LocalSlotManager managed-include contract.
// This is a bounded configuration transaction, not general Include expansion.
internal sealed class ApacheLanFiles
{
    private const string Begin="# BEGIN SOKNA LOCAL MANAGED INCLUDE v1", End="# END SOKNA LOCAL MANAGED INCLUDE v1", Header="# SOKNA-MANAGED-APACHE-VHOST v1";
    private const string Srvroot="$"+"{SRVROOT}";
    private static readonly Regex Includes=new(@"(?im)^[ \t]*Include(?:Optional)?\b");
    private static readonly Regex IncludeLine=new(@"(?im)^[ \t]*Include[ \t]+(?:""([^""\r\n]+)""|([^ \t\r\n]+))[ \t]*\r?$");
    private static readonly Regex AllListen=new(@"(?im)^[ \t]*Listen\b");
    private static readonly Regex Listener=new(@"(?im)^[ \t]*Listen[ \t]+(127\.0\.0\.1|0\.0\.0\.0):([0-9]+)[ \t]*\r?$");
    private static readonly Regex Vhost=new(@"(?im)^[ \t]*<VirtualHost[ \t]+(\*|127\.0\.0\.1|localhost):([0-9]+)>[ \t]*\r?$");
    private static readonly Regex VhostEnd=new(@"(?im)^[ \t]*</VirtualHost>[ \t]*\r?$");
    private static readonly Regex LanBlock=new(@"(?ms)^# BEGIN SOKNA LAN ACCESS\r?\n.*?^# END SOKNA LAN ACCESS[ \t]*\r?\n?");
    private static readonly Regex Access=new(@"(?im)^([ \t]*)Require[ \t]+(?:all[ \t]+granted|local|ip[ \t]+127\.0\.0\.1[ \t]+::1(?:[ \t]+[0-9./]+)?)[ \t]*\r?$");
    private static readonly Regex Dir=new(@"(?ims)^[ \t]*<Directory[ \t]+""([^""]+)"">[ \t]*\r?\n.*?^[ \t]*</Directory>[ \t]*\r?$");
    private static readonly Regex Doc=new(@"(?im)^[ \t]*DocumentRoot[ \t]+(?:""([^""\r\n]+)""|([^ \t\r\n]+))[ \t]*\r?$");
    private static readonly UTF8Encoding Utf8=new(false,true);
    private readonly byte[] mainBytes;
    private readonly byte[]? childBytes;
    private readonly string mainText, apacheRoot;
    private readonly string? childText;
    internal string MainPath {get;}
    internal string? ChildPath {get;}
    internal int Port {get;}
    internal bool Enabled {get;}
    internal string? DocumentRoot {get;}
    internal bool HasLanBlock=>LanBlock.IsMatch(mainText)||childText!=null&&LanBlock.IsMatch(childText);
    internal string Text=>mainText+"\n"+childText;
    internal bool IsManagedInclude=>ChildPath!=null;
    private static InvalidDataException Bad(string code)=>new(code);
    private static byte[] ReadBytes(string path)
    {
        if(!File.Exists(path)||PrerequisiteInspection.IsReparsePath(path)||new FileInfo(path).Length>1024*1024)
            throw Bad("apache_include_path_unverified");
        return File.ReadAllBytes(path);
    }
    private static string Decode(byte[] b)=>Utf8.GetString(b).TrimStart('\uFEFF');
    internal static bool HasManagedInclude(string text)=>text.Contains(Begin,StringComparison.Ordinal)||text.Contains(End,StringComparison.Ordinal);
    private static Match FindInclude(string text)
    {
        if(Regex.Matches(text,Regex.Escape(Begin)).Count!=1||Regex.Matches(text,Regex.Escape(End)).Count!=1)
            throw Bad("apache_include_marker_ambiguous");
        var block=Regex.Match(text,@"(?ms)^"+Regex.Escape(Begin)+@"[ \t]*\r?\n(.*?)^"+Regex.Escape(End)+@"[ \t]*\r?$");
        if(!block.Success||Includes.Matches(text).Count!=1)throw Bad("apache_unverified_include");
        var m=IncludeLine.Matches(block.Groups[1].Value);
        if(m.Count!=1||block.Groups[1].Value.Trim()!=m[0].Value.Trim())throw Bad("apache_include_marker_ambiguous");
        return IncludeLine.Match(text);
    }
    private static string Arg(Match m)=>m.Groups[1].Success?m.Groups[1].Value:m.Groups[2].Value;
    private static string Resolve(string raw,string root,string main)
    {
        if(raw.Contains(Srvroot,StringComparison.Ordinal)||!Path.IsPathFullyQualified(raw))
        {
            var def=Regex.Matches(main,@"(?im)^[ \t]*Define[ \t]+SRVROOT[ \t]+""([^""]+)""[ \t]*\r?$");
            var srv=Regex.Matches(main,@"(?im)^[ \t]*ServerRoot[ \t]+""([^""]+)""[ \t]*\r?$");
            if(def.Count!=1||srv.Count!=1||!PrerequisiteInspection.Same(def[0].Groups[1].Value,root)||
               (srv[0].Groups[1].Value!=Srvroot&&!PrerequisiteInspection.Same(srv[0].Groups[1].Value,root)))
                throw Bad("apache_server_root_unverified");
            raw=raw.Replace(Srvroot,root,StringComparison.Ordinal);
        }
        if(raw.Contains('$')||raw.Contains('*')||raw.Contains('?')||raw.Contains('"')||
           raw.Any(char.IsControl)||raw.StartsWith(@"\\",StringComparison.Ordinal))
            throw Bad("apache_include_path_unverified");
        return PrerequisiteInspection.Full(Path.IsPathFullyQualified(raw)?raw:Path.Combine(root,raw))
            ??throw Bad("apache_include_path_unverified");
    }
    internal static ApacheLanFiles Read(string path)
    {
        var main=ReadBytes(path);string text=Decode(main);string? childPath=null;byte[]? child=null;
        if(HasManagedInclude(text))
        {
            string root=Directory.GetParent(Path.GetDirectoryName(path)!)!.FullName;
            childPath=Resolve(Arg(FindInclude(text)),root,text);
            string prefix=Path.TrimEndingDirectorySeparator(Path.GetDirectoryName(path)!)+"\\";
            if(!childPath.StartsWith(prefix,StringComparison.OrdinalIgnoreCase)||PrerequisiteInspection.Same(childPath,path))
                throw Bad("apache_include_path_unverified");
            child=ReadBytes(childPath);
        }
        return new(path,main,childPath,child);
    }
    private ApacheLanFiles(string path,byte[] main,string? include,byte[]? child)
    {
        MainPath=path;ChildPath=include;mainBytes=main;childBytes=child;
        mainText=Decode(main);childText=child==null?null:Decode(child);
        apacheRoot=Directory.GetParent(Path.GetDirectoryName(path)!)!.FullName;
        if(childText==null)
        {
            (Port,Enabled)=LanAccess.ReadListener(mainText);
            var docs=Doc.Matches(mainText);DocumentRoot=docs.Count==1?PrerequisiteInspection.Full(Arg(docs[0])):null;
            return;
        }
        if(!Regex.IsMatch(childText,@"\A[ \t\r\n]*"+Regex.Escape(Header)+@"[ \t]*\r?$",RegexOptions.Multiline)||Includes.IsMatch(childText))
            throw Bad("apache_include_header_unverified");
        string clean=LanBlock.Replace(childText,"");
        if(LanBlock.Matches(childText).Count>1||LanBlock.IsMatch(mainText)||
           Regex.Matches(childText,@"(?m)^# BEGIN SOKNA LAN ACCESS[ \t]*\r?$").Count!=LanBlock.Matches(childText).Count||
           Regex.Matches(childText,@"(?m)^# END SOKNA LAN ACCESS[ \t]*\r?$").Count!=LanBlock.Matches(childText).Count)
            throw Bad("apache_lan_marker_ambiguous");
        if(Regex.IsMatch(mainText+"\n"+clean,@"(?im)^[ \t]*(?:LoadModule[ \t]+remoteip_module\b|RemoteIP\w+\b|ProxyPass\w*\b|<Proxy\b|<Location(?:Match)?\b|<DirectoryMatch\b|AuthMerging\b)"))
            throw Bad("apache_managed_include_acl_override");
        if(Regex.IsMatch(mainText,@"(?im)^[ \t]*</?VirtualHost\b"))throw Bad("apache_unverified_vhost");
        var all=mainText+"\n"+clean;var listen=Listener.Matches(all);
        if(listen.Count!=1||AllListen.Matches(all).Count!=1||!int.TryParse(listen[0].Groups[2].Value,out int port)||port<1024||port>65535||port==3306)
            throw Bad("apache_listener_ambiguous");
        Port=port;Enabled=listen[0].Groups[1].Value=="0.0.0.0";
        if(Enabled&&!HasLanBlock)throw Bad("apache_unmanaged_wildcard");
        var vh=Vhost.Matches(clean);var ve=VhostEnd.Matches(clean);
        if(vh.Count!=ve.Count||vh.Count>1||Regex.Matches(clean,@"(?im)^[ \t]*<VirtualHost\b").Count!=vh.Count||
           (vh.Count==1&&(vh[0].Index>=ve[0].Index||vh[0].Groups[2].Value!=port.ToString()||(Enabled&&vh[0].Groups[1].Value!="*"))))
            throw Bad("apache_unverified_vhost");
        var docsChild=Doc.Matches(clean);
        if(docsChild.Count!=1)throw Bad("apache_document_root_ambiguous");
        DocumentRoot=Resolve(Arg(docsChild[0]),apacheRoot,mainText);
        var directory=FindDirectory(clean);
        if(vh.Count==1&&(docsChild[0].Index<vh[0].Index||docsChild[0].Index>ve[0].Index||
            directory.Index<vh[0].Index||directory.Index+directory.Length>ve[0].Index))
            throw Bad("apache_unverified_vhost");
        if(vh.Count==0)
        {
            var docsMain=Doc.Matches(mainText);
            if(docsMain.Count>1||docsMain.Count==1&&!PrerequisiteInspection.Same(Resolve(Arg(docsMain[0]),apacheRoot,mainText),DocumentRoot))
                throw Bad("apache_document_root_ambiguous");
        }
        foreach(var source in new[]{mainText,clean})
            foreach(Match m in Dir.Matches(source))
            {
                string raw=m.Groups[1].Value;if(raw=="/")continue;
                string d=Resolve(raw,apacheRoot,mainText);
                if(d.StartsWith(DocumentRoot+"\\",StringComparison.OrdinalIgnoreCase)||
                   (source==mainText&&PrerequisiteInspection.Same(d,DocumentRoot)))
                    throw Bad("apache_managed_include_acl_override");
            }
        if(Regex.IsMatch(clean,@"(?im)^[ \t]*(?:Alias(?:Match)?|ScriptAlias(?:Match)?|Redirect\w*|<Files(?:Match)?\b)[ \t]+"))
            throw Bad("apache_managed_include_acl_override");
    }
    private Match FindDirectory(string text)
    {
        var dirs=Dir.Matches(text).Cast<Match>().Where(m=>
            PrerequisiteInspection.Same(Resolve(m.Groups[1].Value,apacheRoot,mainText),DocumentRoot)).ToArray();
        if(dirs.Length!=1||Access.Matches(dirs[0].Value).Count!=1)throw Bad("apache_web_directory_acl_ambiguous");
        foreach(var line in dirs[0].Value.Split('\n').Skip(1).SkipLast(1))
        {
            var v=line.Trim();
            if(v.Length==0||v.StartsWith("#",StringComparison.Ordinal)||Access.IsMatch(v)||
                Regex.IsMatch(v,@"(?i)^(?:Options[ \t]+[A-Za-z+\- \t]+|AllowOverride[ \t]+(?:All|None)|DirectoryIndex[ \t]+[A-Za-z0-9._ \t]+)$"))continue;
            throw Bad("apache_web_directory_acl_unsupported");
        }
        return dirs[0];
    }
    internal ApacheLanFiles Render(string webPublic,LanPolicy policy)
    {
        policy=LanAccess.Validate(policy);
        if(childText==null)return new(MainPath,Utf8.GetBytes(LanAccess.Render(mainText,webPublic,policy)),null,null);
        if(!PrerequisiteInspection.Same(DocumentRoot,webPublic))throw Bad("apache_document_root_mismatch");
        string child=LanBlock.Replace(childText,""),main=mainText;
        var directory=FindDirectory(child);
        string allow="Require ip 127.0.0.1 ::1"+(policy.Enabled?" "+policy.Network:"");
        string updated=Access.Replace(directory.Value,m=>m.Groups[1].Value+allow,1);
        child=child[..directory.Index]+updated+child[(directory.Index+directory.Length)..];
        string listener="Listen "+(policy.Enabled?"0.0.0.0":"127.0.0.1")+":"+Port;
        if(Listener.IsMatch(main))main=Listener.Replace(main,listener,1);
        else child=Listener.Replace(child,listener,1);
        if(Vhost.IsMatch(child))child=Vhost.Replace(child,"<VirtualHost "+(policy.Enabled?"*":"127.0.0.1")+":"+Port+">",1);
        string w=webPublic.Replace('\\','/');
        var block=new StringBuilder("\r\n# BEGIN SOKNA LAN ACCESS\r\n");
        foreach(string sub in new[]{"setup","internal","lan-staff"})
            block.Append("<Directory \"").Append(w).Append('/').Append(sub).Append("\">\r\n    Require ip 127.0.0.1 ::1\r\n</Directory>\r\n");
        // Apply the same subnet guard to all URL mappings in this vhost;
        // And preserves preceding authorization, rather than granting access.
        block.Append("<Location \"/\">\r\n    AuthMerging And\r\n    ").Append(allow).Append("\r\n</Location>\r\n");
        block.Append("<LocationMatch \"^/(?:setup|internal|lan-staff)(?:/|$)\">\r\n    AuthMerging And\r\n    Require ip 127.0.0.1 ::1\r\n</LocationMatch>\r\n");
        block.Append("# END SOKNA LAN ACCESS\r\n");
        var end=VhostEnd.Match(child);
        child=end.Success?child.Insert(end.Index,block.ToString()):child+block;
        return new(MainPath,main==mainText?mainBytes:Utf8.GetBytes(main),ChildPath,Utf8.GetBytes(child));
    }
    internal bool MatchesDisk()
    {
        try{
            var now=Read(MainPath);
            return (ChildPath==null?now.ChildPath==null:PrerequisiteInspection.Same(ChildPath,now.ChildPath))&&
                mainBytes.SequenceEqual(now.mainBytes)&&(childBytes==null?now.childBytes==null:now.childBytes!=null&&childBytes.SequenceEqual(now.childBytes));
        }catch{return false;}
    }
    internal void Backup(string suffix)
    {
        File.WriteAllBytes(MainPath+suffix,mainBytes);
        if(ChildPath!=null)File.WriteAllBytes(ChildPath+suffix,childBytes!);
    }
    internal void Write()
    {
        // Caller holds the existing operation lock and Apache is stopped.
        // On enable restrict the include before opening a main listener.
        // On disable close the main listener first.
        if(ChildPath==null){Put(MainPath,mainBytes);return;}
        if(Enabled){Put(ChildPath,childBytes!);Put(MainPath,mainBytes);}
        else{Put(MainPath,mainBytes);Put(ChildPath,childBytes!);}
    }
    private static void Put(string p,byte[] b)
    {
        if(!b.SequenceEqual(ReadBytes(p)))LanAccess.WriteAtomic(p,b);
    }
    internal void Validate(Action<string> validateMain)
    {
        string tmp=Path.Combine(Path.GetDirectoryName(MainPath)!,"httpd.sokna-lan-"+Guid.NewGuid().ToString("N")+".conf");
        string? ctmp=null;
        try{
            string text=mainText;
            if(ChildPath!=null)
            {
                ctmp=Path.Combine(Path.GetDirectoryName(ChildPath)!,"sokna-lan-"+Guid.NewGuid().ToString("N")+".conf");
                File.WriteAllBytes(ctmp,childBytes!);
                var m=FindInclude(text);
                text=text[..m.Index]+"Include \""+ctmp.Replace('\\','/')+"\""+text[(m.Index+m.Length)..];
            }
            File.WriteAllText(tmp,text,Utf8);
            validateMain(tmp);
        }finally{
            File.Delete(tmp);
            if(ctmp!=null)File.Delete(ctmp);
        }
    }
}
