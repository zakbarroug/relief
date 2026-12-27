"""Noms de lieux africains et voisins, lus directement chez Overture Maps (ODbL). Usage : python b1_noms.py <divisions.parquet>"""
import os, sys
import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc
VERSION = "2026-12-16.0"
s = fs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=os.environ.get("HTTPS_PROXY"))
d = ds.dataset(f"overturemaps-us-west-2/release/{VERSION}/theme=divisions/type=division/", filesystem=s, format="parquet")
b = lambda k: pc.field("bbox", k)
zone = (b("xmin") > -26) & (b("xmin") < 58) & (b("ymin") > -36) & (b("ymin") < 38)
champs = {k: pc.field(k) for k in ("id", "country", "region", "subtype", "class", "population", "wikidata")}
champs |= {"nom": pc.field("names", "primary"), "noms": pc.field("names", "common"), "lon": b("xmin"), "lat": b("ymin")}
t = d.to_table(columns=champs, filter=zone).to_pandas()
t.to_parquet(sys.argv[1]); print(len(t), t.subtype.value_counts().to_dict())
