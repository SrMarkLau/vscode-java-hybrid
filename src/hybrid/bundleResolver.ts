import * as fs from 'fs';
import * as path from 'path';

type Routes = Record<string, string[]>;

// Resolve only installed contributors. A standalone upstream build has no routes.
export function resolveHybridExtensions(id: string, contributed: unknown, directory: string): unknown {
	if (!Array.isArray(contributed) || !contributed.length ||
		(id !== 'vscjava.vscode-java-debug' && id !== 'vscjava.vscode-java-test')) {
		return contributed;
	}
	const file = path.join(directory, 'routes.json');
	if (!fs.existsSync(file)) {
		return contributed;
	}
	const routes: Routes = JSON.parse(fs.readFileSync(file, 'utf8'));
	const files = routes[id];
	if (!Array.isArray(files) || !files.length) {
		throw new Error(`Missing Java Hybrid route for ${id}`);
	}
	return files.map(name => {
		if (path.basename(name) !== name || !name.endsWith('.jar')) {
			throw new Error('Invalid Java Hybrid bundle name');
		}
		return path.join(directory, name);
	});
}
