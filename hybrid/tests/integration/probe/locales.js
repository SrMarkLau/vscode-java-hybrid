const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vscode = require('vscode');

exports.run = async () => {
  const locale = process.env.HYBRID_LOCALE;
  const report = process.env.HYBRID_LOCALE_REPORT;
  try {
    const extension = vscode.extensions.getExtension('redhat.java');
    const read = file => fs.readFileSync(path.join(extension.extensionPath, file), 'utf8');
    const catalog = require('../../../i18n/' + locale + '.json');
    const pkg = extension.packageJSON;
    assert.equal(vscode.env.language, locale);
    assert.equal(pkg.displayName, 'Java Hybrid - ' + pkg.version + ' - r' + pkg.hybridRevision);
    assert.equal(pkg.description, catalog.manifest['hybrid.description']);
    const command = pkg.contributes.commands.find(c => c.command === 'javaHybrid.select');
    assert.equal(command.title.value ?? command.title, catalog.manifest['hybrid.select']);
    const changelog = read('changelog.md');
    assert.ok(changelog.startsWith('# Java Hybrid'));
    assert.ok(changelog.includes('## ' + pkg.version + '-r' + pkg.hybridRevision));
    assert.ok(changelog.includes('# Red Hat — Language Support for Java'));
    assert.ok(read('readme.md').startsWith('# Java Hybrid'));
    await vscode.commands.executeCommand('extension.open', 'redhat.java', 'changelog');
    await new Promise(resolve => setTimeout(resolve, 2500));
    const tab = vscode.window.tabGroups.activeTabGroup.activeTab;
    assert.match(tab.label, /Java Hybrid/);
    fs.writeFileSync(report, JSON.stringify({locale, tab: tab.label, title: command.title, path: extension.extensionPath}));
  } catch (error) {
    fs.writeFileSync(report, JSON.stringify({locale, error: error.stack}));
    throw error;
  }
};
