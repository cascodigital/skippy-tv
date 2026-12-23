#!/bin/bash
# Rebuilds cards/sendspin.js (sendspin-js, Apache-2.0) in a temp dir. Needs node/npm.
set -e
P=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
cp "$P/entry.js" "$W/"; cd "$W"; echo '{"private":true}' > package.json
npm i --ignore-scripts --no-audit --no-fund @sendspin/sendspin-js@6.1.0 esbuild@0.25 >/dev/null
./node_modules/.bin/esbuild entry.js --bundle --minify --format=iife --target=chrome90 --legal-comments=inline \
  --banner:js='/* sendspin-js 6.1.0, Apache-2.0, https://github.com/Sendspin/sendspin-js */' --outfile="$P/../../cards/sendspin.js"
