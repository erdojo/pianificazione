#!/bin/sh
# pubblica: timbra la versione in index.html e version.txt, controlla la sintassi, poi commit e push
set -e
cd "$(dirname "$0")"
B=$(date -u +%m%d-%H%M%S)
sed -i -E 's/^const BUILD="[^"]*";/const BUILD="'"$B"'";/' index.html
printf '%s\n' "$B" > version.txt
python3 -c "import re;open('/tmp/dash.js','w',encoding='utf-8').write(re.findall(r'<script>(.*?)</script>',open('index.html',encoding='utf-8').read(),re.S)[-1])"
node --check /tmp/dash.js
git add -A
git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -q -m "$1"
git push -q origin main
echo "pubblicato $B $(git log --oneline -1)"
