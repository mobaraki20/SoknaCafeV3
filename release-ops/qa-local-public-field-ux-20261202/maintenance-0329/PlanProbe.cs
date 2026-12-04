using Sokna.Maintenance.Core;
using System.IO;
using System;
if(args.Length!=1)throw new Exception("PROBE_ARGUMENTS");
var root=args[0];
string P(string n)=>Path.Combine(root,n);
void Need(bool b,string code){if(!b)throw new Exception(code);}
void Accept(string a,string b,int count){var p=RoutineLocalDatabase.Plan(P(a),P(b));Need(p.RequiresMigration&&p.TargetCount==count,"PLAN_"+a+"_"+b);}
void Refuse(string a,string b){try{_=RoutineLocalDatabase.Plan(P(a),P(b));}catch(InvalidDataException e) when(e.Message=="LOCAL_MIGRATIONS_NOT_APPEND_ONLY"){return;}throw new Exception("EXPECTED_APPEND_ONLY_REJECTION_"+a+"_"+b);}
Accept("HB","HG",94);Accept("GF","HG",94);
Accept("HG","A",95);Accept("A","B",96);
Accept("HB","A",95);Accept("HB","B",96);Accept("GF","B",96);
Accept("GF","HB",94);
Need(!RoutineLocalDatabase.Plan(P("HG"),P("HG")).RequiresMigration,"UNCHANGED_WRONG");
Refuse("HG","HB");Refuse("B","A");
foreach(var n in new[]{"partial","wrong-noop","other-change","removed","earlier-add","future-tampered-prefix","future-missing","future-rewrite"})Refuse("HB",n);
Refuse("A","B-rewrites-A");
Console.WriteLine("PASS 8 forward plans, unchanged catalog, 11 unauthorized or reverse plans rejected; cumulative legacy origins and two future versions");
