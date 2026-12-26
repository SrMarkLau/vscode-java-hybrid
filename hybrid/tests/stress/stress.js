const v=require('vscode'),fs=require('fs'),path=require('path');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
async function timeout(p,ms){let t;try{return await Promise.race([p,new Promise((_,reject)=>t=setTimeout(()=>reject(Error('timeout')),ms))])}finally{clearTimeout(t)}}
exports.run=async()=>{
 const folder=v.workspace.workspaceFolders[0],root=folder.uri.fsPath;
 const file=root+'-'+process.env.HYBRID_RUN+'.jsonl';
 const log=row=>fs.appendFileSync(file,JSON.stringify(row)+'\n');
 try{
 const explicit=process.env.HYBRID_EXIT_TEST==='1';
 const main=explicit?'ExitApp':'App';
 const doc=await v.workspace.openTextDocument(path.join(root,'src/main/java/demo/'+main+'.java'));
 await v.window.showTextDocument(doc);
 const ext=v.extensions.getExtension('redhat.java');
 log({ext:ext.extensionPath});
 const api=await timeout(ext.activate(),60000);
 if(!await timeout(api.serverReady(),120000))throw Error('server unavailable');
 await api.getClasspaths(doc.uri.toString(),{scope:'runtime'});
 const bp=new v.SourceBreakpoint(new v.Location(doc.uri,new v.Position(5,0)));
 v.debug.addBreakpoints([bp]);
 try{
 for(let i=0;i<Number(process.env.HYBRID_COUNT);i++){
 const row={i,delay:[1500,100,350][i%3],output:'',errors:[]};
 const name='JDWP '+i;
 if(i)await delay(250); // Let the previous debug session finish disposing its adapter.
 let finish;
 const done=new Promise(r=>finish=r);
 const listener=v.debug.onDidTerminateDebugSession(s=>{if(s.name===name)finish()});
 const tracker=v.debug.registerDebugAdapterTrackerFactory('java',{createDebugAdapterTracker(s){
 if(s.name!==name)return;
 row.session=s.id;
 return {onWillReceiveMessage(m){row.lastRequest=m.command},onDidSendMessage(m){
 if(m.event)row.lastEvent=m.event;
 if(m.type==='response'&&!m.success)row.errors.push([m.command,m.message]);
 if(m.event==='output')row.output+=m.body.output;
 if(m.event==='exited'){if('exit' in row)row.errors.push('duplicate exit');row.exit=m.body.exitCode;}
 if(m.event==='stopped'){
 const threadId=m.body.threadId;
 row.reason=m.body.reason;
 (async()=>{
 const frame=(await s.customRequest('stackTrace',{threadId})).stackFrames[0];
 row.line=frame.line;
 row.answer=(await s.customRequest('evaluate',{frameId:frame.id,expression:'answer',context:'watch'})).result;
 await delay(row.delay);
 await s.customRequest('continue',{threadId});
 })().catch(e=>row.errors.push(e.message));
 }
 }};
 }});
 try{
 if(!await timeout(v.debug.startDebugging(folder,{type:'java',name,request:'launch',mainClass:'demo.'+main,console:'internalConsole'}),30000))throw Error('launch failed');
 row.launched=true;
 await timeout(done,30000);
 row.ok=row.reason==='breakpoint'&&row.line===6&&row.answer==='42'&&row.output.includes('HYBRID 42 JVM 1.7.0_352')&&!/JDWP|JNI_ENV/.test(row.output)&&!row.errors.length&&row.exit===(explicit?17:0)&&(!explicit||row.output.includes('HOOK COMPLETE'));
 log(row);
 }catch(e){log({...row,ok:false,error:e.message});throw e}
 finally{listener.dispose();tracker.dispose()}
 }
 }finally{v.debug.removeBreakpoints([bp])}
 }catch(e){log({error:e.stack});throw e}
};
