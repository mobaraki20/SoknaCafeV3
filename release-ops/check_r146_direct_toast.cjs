/* Existing R146 direct-call contract only. QA/source read-only, not a release decision. */
const ts = require('typescript');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const root = path.resolve(process.argv[2] || '.');
const findings = [];
let scanned = 0;
function property(node) {
  if (ts.isPropertyAccessExpression(node)) return node.name.text;
  if (ts.isElementAccessExpression(node) && ts.isStringLiteral(node.argumentExpression)) return node.argumentExpression.text;
  return null;
}
function isUI(node) {
  return (ts.isIdentifier(node) && node.text === 'SoknaUI') || property(node) === 'SoknaUI';
}
function scan(dir) {
  for (const e of fs.readdirSync(dir, {withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))) {
    const p = path.join(dir,e.name);
    if (e.isDirectory()) scan(p);
    else if (e.isFile() && p.endsWith('.js')) {
      scanned++;
      const raw=fs.readFileSync(p), text=raw.toString('utf8');
      const sf=ts.createSourceFile(p,text,ts.ScriptTarget.Latest,true,ts.ScriptKind.JS);
      if(sf.parseDiagnostics.length) throw Error(`Unparseable JS: ${p}`);
      function visit(n) {
        if(ts.isCallExpression(n) && property(n.expression)==='toast' && isUI(n.expression.expression)) {
          const args=n.arguments;
          const badTone=(expr)=>{
            if(ts.isStringLiteral(expr)||ts.isNoSubstitutionTemplateLiteral(expr)) return !['success','info','warning','danger'].includes(expr.text);
            if(ts.isConditionalExpression(expr)) return badTone(expr.whenTrue)||badTone(expr.whenFalse);
            if(ts.isParenthesizedExpression(expr)) return badTone(expr.expression);
            return false; // Runtime/dynamic values are not certified by this static check.
          };
          const invalidLiteralTone=Boolean(args[1] && ts.isObjectLiteralExpression(args[1]) && args[1].properties.some(p=>ts.isPropertyAssignment(p) && (p.name.getText(sf)==='tone'||p.name.getText(sf)==="'tone'"||p.name.getText(sf)==='"tone"') && badTone(p.initializer)));
          const definiteMismatch=args.length>2 || (args[1] && (ts.isStringLiteral(args[1]) || ts.isNumericLiteral(args[1]) || args[1].kind===ts.SyntaxKind.TrueKeyword || args[1].kind===ts.SyntaxKind.FalseKeyword || args[1].kind===ts.SyntaxKind.NullKeyword));
          const state=invalidLiteralTone?'INVALID_LITERAL_TOAST_TONE':definiteMismatch?'INVALID_POSITIONAL_CONTRACT':args.length===1 || (args.length===2 && ts.isObjectLiteralExpression(args[1]))?'MATCHES_DIRECT_CONTRACT':'REVIEW_DYNAMIC_OR_MISSING_ARGUMENT';
          findings.push({path:path.relative(root,p).split(path.sep).join('/'),line:sf.getLineAndCharacterOfPosition(n.getStart(sf)).line+1,file_sha256:crypto.createHash('sha256').update(raw).digest('hex'),args:args.length,status:state});
        }
        ts.forEachChild(n,visit);
      }
      visit(sf);
    }
  }
}
scan(root);
const report={schema:'sokna-r146-direct-toast-contract-v1',scope:'Direct SoknaUI.toast calls only; no claim of complete event coverage, dynamic behavior or release acceptance',typescript_version:ts.version,js_files_scanned:scanned,counts:Object.fromEntries(['MATCHES_DIRECT_CONTRACT','INVALID_POSITIONAL_CONTRACT','INVALID_LITERAL_TOAST_TONE','REVIEW_DYNAMIC_OR_MISSING_ARGUMENT'].map(k=>[k,findings.filter(x=>x.status===k).length])),findings};
console.log(JSON.stringify(report,null,2));
if(!findings.length || findings.some(x=>x.status!=='MATCHES_DIRECT_CONTRACT')) process.exitCode=2;
