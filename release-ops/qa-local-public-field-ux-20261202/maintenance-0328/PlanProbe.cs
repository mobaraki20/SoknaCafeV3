using Sokna.Maintenance.Core;
using System.IO;
using System;
if(args.Length!=2)throw new Exception("PROBE_ARGUMENTS");
var mode=args[0];var root=args[1];
string P(string n)=>Path.Combine(root,n);
void Need(bool b,string code){if(!b)throw new Exception(code);}
void Refuse(string a,string b){try{_=RoutineLocalDatabase.Plan(a,b);}catch(InvalidDataException e) when(e.Message=="LOCAL_MIGRATIONS_NOT_APPEND_ONLY"){return;}throw new Exception("EXPECTED_APPEND_ONLY_REJECTION");}
if(mode=="legacy"){
  Refuse(P("HB"),P("HG"));Refuse(P("GF"),P("HG"));
  Console.WriteLine("PASS original 0.3.27 rejects exact HB and GF retirement: LOCAL_MIGRATIONS_NOT_APPEND_ONLY");
  return;
}
if(mode!="fixed")throw new Exception("PROBE_MODE");
foreach(var origin in new[]{"HB","GF"}){
 var p=RoutineLocalDatabase.Plan(P(origin),P("HG"));
 Need(p.RequiresMigration&&p.TargetFingerprint=="migration-ledger-sha256-v1:189ba1c5e62d07b4ed949f92b9e611bd17b505a664551afcad694928afb03a1b"&&p.TargetCount==94&&p.SourceCount==(origin=="HB"?94:93),"RETIREMENT_PLAN_WRONG");
}
Need(!RoutineLocalDatabase.Plan(P("HB"),P("HB")).RequiresMigration,"UNCHANGED_WRONG");
Need(RoutineLocalDatabase.Plan(P("GF"),P("HB")).RequiresMigration,"ORDINARY_APPEND_WRONG");
Refuse(P("HG"),P("HB"));
foreach(var n in new[]{"partial","wrong-noop","other-change","removed","earlier-add"})Refuse(P("HB"),P(n));
Console.WriteLine("PASS exact retirement both origins, ordinary append, unchanged, reverse and five invalid catalog changes");
