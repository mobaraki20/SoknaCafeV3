# QA only: patch known 6.2.11 source, never build or publish a production installer.
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1])
service=root/'src/Sokna.PrintAgent.Service'
def pin(p,expected):
    raw=p.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected,p
    return raw.decode()
def rep(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=service/'PrintAgentService.cs'
s=pin(p,'e2206862497c55022ce4b3709108ea5dfbfddf57')
s=rep(s,'    private long _reportWorkGeneration;', '''    private long _reportWorkGeneration;
    private long _reportIntentGeneration;
    private long _reportWorkIntentGeneration;''')
s=rep(s,'                    _nextReportDispatch=DateTimeOffset.UtcNow+(summary.Attempted==0?EmptyReportInterval:ActiveReportInterval);','''                    // An earlier report pass cannot postpone an outcome committed while it ran.
                    _nextReportDispatch=ReportDispatchTiming.NextAfterResult(DateTimeOffset.UtcNow,
                        _reportWorkIntentGeneration,_reportIntentGeneration,summary.LastErrorCode is not null,
                        summary.Attempted,EmptyReportInterval,ActiveReportInterval);''')
s=rep(s,'                _reportWorkGeneration=generation;','''                _reportWorkGeneration=generation;
                _reportWorkIntentGeneration=_reportIntentGeneration;''')
s=rep(s,'        await _store.CommitOutcomeAndReportAsync(job,outcome,report,ct);\n        _nextReportDispatch=DateTimeOffset.MinValue;','''        await _store.CommitOutcomeAndReportAsync(job,outcome,report,ct);
        _reportIntentGeneration++;
        _nextReportDispatch=DateTimeOffset.MinValue;''')
p.write_bytes(s.encode())
p=service/'SingleFlightWork.cs'
s=pin(p,'3c0dbe6f2a33f777ce7668094992e8cb6a75fd6b')
s=rep(s,'''            finally
            {
                try{completionPulse();}catch{}
            }
        },CancellationToken.None);
        return true;''','''        },CancellationToken.None);
        // Signal after Task completion, not from its finally block before IsCompleted.
        _=_task.ContinueWith(_=>{try{completionPulse();}catch{}},CancellationToken.None,
            TaskContinuationOptions.ExecuteSynchronously,TaskScheduler.Default);
        return true;''')
p.write_bytes(s.encode())
p=service/'ReportDispatchTiming.cs'
assert not p.exists()
p.write_text('''namespace Sokna.PrintAgent.Service;
internal static class ReportDispatchTiming
{
    internal static DateTimeOffset NextAfterResult(DateTimeOffset now,long startedGeneration,long currentGeneration,
        bool hadError,int attempted,TimeSpan emptyInterval,TimeSpan activeInterval)
        => !hadError&&startedGeneration!=currentGeneration ? now : now+(attempted==0?emptyInterval:activeInterval);
}
''',encoding='utf-8')
print('QA patch applied to pinned 6.2.11 service sources; no version or installer changes')
