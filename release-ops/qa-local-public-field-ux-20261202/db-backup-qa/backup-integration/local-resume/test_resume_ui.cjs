'use strict';
// Execute the actual panel identity functions and Public render branch in a DOM double.
// This is not a browser or HTTP acceptance test.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
if(process.argv.length!==4)throw Error('usage: node test_resume_ui.cjs <actual-system-diagnostics.js> <probe-fixture.json>');
const src=fs.readFileSync(process.argv[2],'utf8'),fixtures=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const begin=src.indexOf('function publicObservedIdentity(probe)'),end=src.indexOf('function renderEarlyPublicVersion(cached)',begin);
assert.ok(begin>=0&&end>begin);
const renderStart=src.indexOf('const pc=(updates?.components||[]).find(x=>x.id===\'public-edge\')'),renderEnd=src.indexOf('\nfunction renderAutomaticBackupStatus()',renderStart);
assert.ok(renderStart>=0&&renderEnd>renderStart);
const segment=src.slice(renderStart,renderEnd);assert.ok(segment.endsWith('}'));
const nodes=new Map();const $=sel=>{if(!nodes.has(sel))nodes.set(sel,{disabled:false,hidden:false,textContent:'',querySelector:()=>({textContent:''})});return nodes.get(sel);};
const context=vm.createContext({$,shortVersion:s=>s,updates:{components:[]},displayVersions:{public:''},snap:{components:{}},versionBadge(){},renderPublicVersionEvidence(){},controlsDisabled:(sels,value)=>sels.forEach(s=>$(s).disabled=Boolean(value)),setEmergencyLink(){}});
vm.runInContext(src.slice(begin,end)+'\nfunction renderPublicBranch(probe){const publicLiveRefresh=probe,ps=$("[data-public-staged]");'+segment,context);
const run=p=>{nodes.clear();context.probe=p;return vm.runInContext('renderPublicBranch(probe);JSON.stringify(publicPendingResumeIdentity(probe))',context);};
const check=(condition,label)=>{assert.ok(condition,label);console.log('PASS '+label);};
const locked=()=> $('[data-public-update-upload] button').disabled&&$('[data-public-update-upload] input').disabled&&$('[data-public-repair]').disabled&&$('[data-public-rollback]').disabled;
const correct=JSON.stringify(fixtures.identity);
check(run(fixtures.postcommit)===correct&&!$('[data-public-activate]').disabled&&$('[data-public-activate]').textContent==='ادامه تأیید نصب'&&locked(),'valid final-release identity enables existing continuation only');
check($('[data-public-staged]').textContent.includes('بدون نصب مجدد')&&!$('[data-public-staged]').hidden,'panel describes finishing maintenance, not installing again');
const malformed=structuredClone(fixtures.postcommit);malformed.routine_update.maintenance_release_resume=null;
check(run(malformed)==='null'&&$('[data-public-activate]').disabled&&locked(),'unproven continuation blocks every mutating control');
const wrongTree=structuredClone(fixtures.postcommit);wrongTree.routine_update.maintenance_release_resume.tree='a'.repeat(64);
check(run(wrongTree)==='null'&&$('[data-public-activate]').disabled&&locked(),'wrong tree disables continuation');
const stale=structuredClone(fixtures.postcommit);stale.status='failed';
check(run(stale)==='null'&&$('[data-public-activate]').disabled&&locked(),'stale status cannot enable continuation');
check(run(fixtures.ordinary)===correct&&!$('[data-public-activate]').disabled&&locked(),'ordinary pending confirmation retains existing behavior');
check(run(fixtures.completed)==='null'&&$('[data-public-activate]').disabled&&!$('[data-public-update-upload] button').disabled&&!$('[data-public-rollback]').disabled,'completed transaction restores normal panel controls');
console.log('PASS REAL_JS_RENDER_BRANCH_DOM_DOUBLE_ONLY');
