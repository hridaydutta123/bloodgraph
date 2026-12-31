cd ~/.cache/bgbench/uc && mkdir -p debian string elliptic osm retail wiki disease
get(){ curl -sS -L -m 900 --retry 2 -o "$2" "$1" -w "%{http_code} %{size_download} $2\n"; }
get https://deb.debian.org/debian/dists/bookworm/main/binary-amd64/Packages.xz debian/Packages.xz &
get https://stringdb-downloads.org/download/protein.links.v12.0/9606.protein.links.v12.0.txt.gz string/links.txt.gz &
get https://stringdb-downloads.org/download/protein.info.v12.0/9606.protein.info.v12.0.txt.gz string/info.txt.gz &
for f in features edgelist classes; do get https://data.pyg.org/datasets/elliptic/elliptic_txs_$f.csv.zip elliptic/$f.zip & done
get "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip" retail/retail.zip &
get https://snap.stanford.edu/biodata/datasets/10012/files/DG-AssocMiner_miner-disease-gene.tsv.gz disease/dg.tsv.gz &
wait
for t in page pagelinks linktarget redirect; do curl -s -m 20 -I https://dumps.wikimedia.org/simplewiki/latest/simplewiki-latest-$t.sql.gz | grep -iE 'HTTP|length|modified' | tr '\r\n' '  '; echo $t; done
for r in asia/singapore australia-oceania/new-zealand north-america/us/new-york europe/great-britain/england/greater-london europe/germany/berlin; do curl -s -m 20 -L -I https://download.geofabrik.de/$r-latest.osm.pbf | grep -i '^content-length' ; echo $r; done
