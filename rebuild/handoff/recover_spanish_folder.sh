set -e
REPO=tperezdevelopment90/harmnqeeg
LAYER=sha256:27cf9e83a3bec85515ada4883a128715265c8dce6d0e96561b5fdd8951ab5f76
TOKEN=$(curl -s "https://auth.docker.io/token?service=registry.docker.io&scope=repository:$REPO:pull" | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')
curl -L -H "Authorization: Bearer $TOKEN" "https://registry-1.docker.io/v2/$REPO/blobs/$LAYER" -o layer.tar.gz
tar xzf layer.tar.gz usr/HarMNqEEG/application/HarMNqEEG
python3 - <<'PY'
import zipfile
prefix = "fsroot/HarMNqEEG_ma/librarys_compilada_a_integrar/"
z = zipfile.ZipFile("usr/HarMNqEEG/application/HarMNqEEG")
for name in z.namelist():
    if name.startswith(prefix) and not name.endswith("/"):
        z.extract(name, "recovered")
PY
mv recovered/fsroot/HarMNqEEG_ma/librarys_compilada_a_integrar .
rm -r recovered usr layer.tar.gz
ls librarys_compilada_a_integrar | wc -l
