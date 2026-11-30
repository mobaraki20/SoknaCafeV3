using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using Sokna.Maintenance.Core;
if (Environment.GetEnvironmentVariable("GITHUB_ACTIONS")!="true" || Environment.GetEnvironmentVariable("RUNNER_OS")!="Windows") throw new Exception("DISPOSABLE_ONLY");
var package=Path.GetFullPath(args[0]);var report=Path.GetFullPath(args[1]);var version=args[2];
var root=Path.Combine(Path.GetDirectoryName(report)!,"minimum-fixture");
if(Directory.Exists(root))throw new Exception("fixture exists");
var paths=new MaintenancePaths(root);
static string Sha(string p)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
void Need(bool ok,string reason){if(!ok)throw new Exception(reason);}
const string hash="0841e47cb33be3d9a6b25d3127b38af8dea15476287032148e7eeb4acf094bd2";
Need(Sha(package)==hash,"exact 231gq outer");
ReleaseSetManifest m;
using(var archive=ZipFile.OpenRead(package)){
 using var input=archive.GetEntry("release-set.json")!.Open();
 m=JsonSerializer.Deserialize<ReleaseSetManifest>(input,AtomicFile.JsonOptions)!;
}
Need(m.Format=="sokna-maintenance-release-set-v2.1"&&!m.ForInstall&&!m.ProductionPass&&m.Requirements.MaintenanceSupervisorMin=="0.3.22"&&m.Requirements.UpdateEngineMin=="0.3.22","exact quarantine and unchanged minimum");
var baseline=m.SupportedBaselines.Single(b=>b.Local!.Version.Contains(".231gk-")).Local!;
Need(baseline.ManagedTreeSha256=="b8019526c9fcbbe65bc5cf564769e62ca9175b956dfaee8cade6097f60309b52","exact origin identity");
Directory.CreateDirectory(paths.InboxRoot);
var inbox=Path.Combine(paths.InboxRoot,hash+".zip");File.Copy(package,inbox);
var verifier=new ReleaseSetVerifierStager(paths);
var installed=new InstalledReleaseIdentity(baseline,null,version,version,null,null);
var cases=new List<object>();
void NoMutation(){
 Need(!Directory.Exists(paths.StagingRoot)&&!File.Exists(paths.ReleaseSequenceStatePath)&&!Directory.Exists(paths.OperationsRoot)&&!File.Exists(paths.InstalledReleaseIdentityPath)&&Sha(inbox)==hash,"no writes outside fixture inbox");
}
void Reject(InstalledReleaseIdentity candidate,string reason){
 try{verifier.VerifyOnly(inbox,candidate);throw new Exception("unexpected acceptance");}
 catch(InvalidDataException e){Need(e.Message==reason,"unexpected failure: "+e.Message);}
 NoMutation();cases.Add(new{status="EXPECTED_REJECTION",reason});
}
if(version=="0.3.18"){
 Reject(installed,"Maintenance Supervisor does not meet the Release Set minimum version.");
}else{
 var r=verifier.VerifyOnly(inbox,installed);
 Need(r.PackageSha256==hash&&r.ArtifactIntegrityVerified&&r.ExactBaselineVerified==true&&r.OperatorAuthorized&&!r.StagePerformed&&!r.ActivationPerformed&&!r.DatabaseMutationPerformed&&!r.PanelActivationReady&&!r.SignedInstallIntent,"read only proof");
 NoMutation();cases.Add(new{status="PASS_VERIFY_ONLY",r.ArtifactIntegrityVerified,r.ExactBaselineVerified,r.PanelActivationReady,r.SignedInstallIntent});
 Reject(installed with {UpdateEngineVersion="0.3.18"},"Update Engine does not meet the Release Set minimum version.");
 Reject(installed with {Local=baseline with {ManagedTreeSha256=new string('0',64)}},"Installed release identity does not match any exact supported baseline.");
}
File.WriteAllText(report,JsonSerializer.Serialize(new{status="PASS_VERSION_ADMISSION_CONTRACT",source_version=version,exact_package_sha256=hash,minimum="0.3.22",cases,modeled_identity=true,actual_installed_binary=false,activation_tested=false,production_authorized=false,delivery_authorized=false},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine("PASS exact 231gq version admission contract "+version);
