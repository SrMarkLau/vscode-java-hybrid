import * as v from 'vscode';
import * as path from 'path';

export interface JavaApi {
  serverReady(): PromiseLike<unknown>;
  getClasspaths(uri: string, options: { scope: 'test' }): PromiseLike<{ classpaths: string[] }>;
}

export function register(c: v.ExtensionContext, api: JavaApi) {
  c.subscriptions.push(v.commands.registerCommand('javaHybrid.junit4',async (uri?: v.Uri)=>{
    if(!v.workspace.isTrusted) throw Error(v.l10n.t('Open a trusted project to run tests.'));
    uri=uri||v.window.activeTextEditor?.document.uri;
    if(!uri||!uri.fsPath.endsWith('.java')) throw Error(v.l10n.t('Open a Java test class.'));
    const doc=await v.workspace.openTextDocument(uri);
    const pkg=doc.getText().match(/^\s*package\s+([\w$\.]+)\s*;/m)?.[1];
    const name=(pkg?pkg+'.':'')+path.basename(uri.fsPath,'.java');
    await api.serverReady();
    const {classpaths}=await api.getClasspaths(uri.toString(),{scope:'test'});
    if(!v.extensions.getExtension('vscjava.vscode-java-debug')) throw Error(v.l10n.t('Install Debugger for Java.'));
    const javaExec=await v.commands.executeCommand('java.execute.workspaceCommand','javaHybrid.resolveTestExecutable',uri.toString());
    if(!javaExec) throw Error(v.l10n.t('Configure the project JDK in java.configuration.runtimes.'));
    return v.debug.startDebugging(v.workspace.getWorkspaceFolder(uri),{
      type:'java',request:'launch',name:'JUnit 4 — '+name,mainClass:'org.junit.runner.JUnitCore',
      javaExec,classPaths:classpaths,args:[name],
      console:'internalConsole',shortenCommandLine:'none'
    });
  }));
}
