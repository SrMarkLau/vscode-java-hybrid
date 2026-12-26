// Compile only the extension host. Webview assets come from the matching distribution.
const path = require('node:path');
const root = process.cwd();
const webpack = require(require.resolve('webpack', { paths: [root] }));
const [config] = require(path.join(root, 'webpack.config.js'));
if (config.entry !== './src/extension.ts' || config.output.filename !== 'extension.js') {
    throw new Error('Review the upstream extension entry point');
}
config.mode = 'production';
config.devtool = false;
config.output.path = path.resolve(process.argv[2]);
webpack(config, (error, stats) => {
    if (error) throw error;
    if (stats.hasErrors()) {
        console.error(stats.toString({ all: false, errors: true, errorDetails: true }));
        process.exitCode = 1;
    } else {
        console.log(stats.toString({ all: false, assets: true, warnings: true }));
    }
});
