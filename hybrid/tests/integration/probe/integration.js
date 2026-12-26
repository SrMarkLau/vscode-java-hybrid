const v=require('vscode'),fs=require('fs'),path=require('path');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
async function timeout(p,ms=45000){let t;try{return await Promise.race([p,new Promise((_,reject)=>t=setTimeout(()=>reject(Error('timeout')),ms))])}finally{clearTimeout(t)}}
exports.run=async()=>{
 const folder=v.workspace.workspaceFolders[0],root=folder.uri.fsPath;
 const log=(...args)=>fs.appendFileSync(root+'-'+process.env.HYBRID_RUN+'.txt',args.join(' ')+'\n');
 try{
 const doc=await v.workspace.openTextDocument(path.join(root,'src/main/java/demo/App.java'));
 await v.window.showTextDocument(doc);
 const ext=v.extensions.getExtension('redhat.java');
 log(ext.extensionPath);
 const pkg=ext.packageJSON;
 const title=pkg.contributes.commands.find(c=>c.command==='javaHybrid.select').title;
 log('locale '+v.env.language+' '+pkg.displayName+' '+JSON.stringify(title));
 const api=await timeout(ext.activate());
 try { await v.commands.executeCommand('javaHybrid.junit4',v.Uri.file(path.join(root,'example.txt'))); }
 catch(e){log('localized message '+e.message)}
 log('ready',await timeout(api.serverReady(),100000));
 const test=await v.workspace.openTextDocument(path.join(root,'src/test/java/demo/AppTest.java'));
 await v.window.showTextDocument(test);
 await delay(4000);
 const uri=test.uri.toString();
 log('settings',JSON.stringify(await api.getProjectSettings(uri,['org.eclipse.jdt.ls.core.vm.location','org.eclipse.jdt.core.compiler.source'])));
 const cp=await api.getClasspaths(uri,{scope:'test'});
 log('cp',JSON.stringify(cp));
 log('diagnostics',JSON.stringify(v.languages.getDiagnostics().flatMap(([u,d])=>d.filter(x=>x.severity===0).map(x=>x.message))));
 const found=await timeout(v.commands.executeCommand('java.execute.workspaceCommand','vscode.java.test.findTestTypesAndMethods',uri));
 log('discovery',JSON.stringify(found).slice(0,1800));
 let ended,stopped=false;
 const tracker=v.debug.registerDebugAdapterTrackerFactory('java',{createDebugAdapterTracker(s){return {
 onWillReceiveMessage(m){if(m.command==='launch')log('launch',m.arguments.javaExec,m.arguments.mainClass)},
 onDidSendMessage(m){
 if(m.type==='response'&&!m.success)log('failed',m.command,m.message,JSON.stringify(m.body));
 if(m.event==='output')log('output',m.body.output.trim());
 if(m.event==='exited')log('exit',m.body.exitCode);
 if(m.event==='stopped'){
 const threadId=m.body.threadId;
 log('stopped',m.body.reason);
 (async()=>{try{
 const frame=(await s.customRequest('stackTrace',{threadId})).stackFrames[0];
 const val=await s.customRequest('evaluate',{frameId:frame.id,expression:'answer',context:'watch'});
 log('line',frame.line,'answer',val.result); stopped=true;
 }catch(e){log('evaluate error',e.message)}finally{ // Allow VS Code's automatic scopes and variable requests to finish before resuming the last line.
 await delay(1500); await s.customRequest('continue',{threadId})}})();
 }
 }}}});
 v.debug.onDidTerminateDebugSession(s=>{log('terminated',s.name);ended?.()});
 const bp=new v.SourceBreakpoint(new v.Location(doc.uri,new v.Position(5,0)));
 v.debug.addBreakpoints([bp]);
 for(const method of (path.basename(root).startsWith('jupiter')?['app','native']:['app','junit','native'])){
 const done=new Promise(r=>ended=r);
 try{
 const marker=path.join(root,'native-result.txt');
 if(method==='native' && fs.existsSync(marker)) fs.unlinkSync(marker);
 if(method==='native') { await v.window.showTextDocument(test); await delay(2000); }
 const start=method==='native'?v.commands.executeCommand('java.test.editor.run'):method==='app'?v.debug.startDebugging(folder,{type:'java',name:'Hybrid test',request:'launch',mainClass:'demo.App',console:'internalConsole'}):v.commands.executeCommand('javaHybrid.junit4',test.uri);
 log(method,'start',await timeout(start,30000));
 await timeout(done,30000);
 if(method==='native') log('native JVM',fs.readFileSync(marker,'utf8'));
 }catch(e){log(method,'error',e.message)}
 v.debug.removeBreakpoints([bp]);
 }
 tracker.dispose();log('finished',stopped);
 }catch(e){log(e.stack);throw e}
};
