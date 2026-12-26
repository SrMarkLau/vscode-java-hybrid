const v=require('vscode'),fs=require('fs'),path=require('path');
exports.run=async()=>{
 const root=v.workspace.workspaceFolders[0].uri.fsPath;
 const log=x=>fs.appendFileSync(root+'.log',x+'\n');
 try{
 const doc=await v.workspace.openTextDocument(path.join(root,'Main.java'));
 await v.window.showTextDocument(doc);
 const ext=v.extensions.getExtension('redhat.java');
 log(ext.extensionPath);
 const pkg=ext.packageJSON;
 const title=pkg.contributes.commands.find(c=>c.command==='javaHybrid.select').title;
 log('locale '+v.env.language+' '+pkg.displayName+' '+JSON.stringify(title)); log(v.extensions.all.filter(e=>e.id.startsWith('vscjava')).map(e=>e.id));
 const api=await ext.activate();
 log('activated '+api.serverMode);
 try { await v.commands.executeCommand('javaHybrid.junit4',v.Uri.file(path.join(root,'example.txt'))); }
 catch(e){log('localized message '+e.message)}
 log('ready '+await api.serverReady());
 const sym=await v.commands.executeCommand('vscode.executeDocumentSymbolProvider',doc.uri);
 log(JSON.stringify(sym?.map(s=>s.name)));
 await new Promise(r=>setTimeout(r,3500));
 log(JSON.stringify(v.languages.getDiagnostics(doc.uri).map(d=>d.message)));
 }catch(e){log(e.stack);throw e}
};
