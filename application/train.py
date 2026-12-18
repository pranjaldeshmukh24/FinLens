"""Train a compact 96-dimensional distributional retrieval model on report text alone."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[name]='2'
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from pathlib import Path
import numpy as np,json,gzip,base64,hashlib
d=Path(__file__).parent/'data'
raw=gzip.decompress((d/'chunks.json.gz').read_bytes()); chunks=json.loads(raw)
vectorizer=TfidfVectorizer(sublinear_tf=True,min_df=4,max_df=.54,max_features=16500,stop_words='english',token_pattern=r'\b[a-z]{3,}\b')
x=vectorizer.fit_transform([r['text'] for r in chunks])
svd=TruncatedSVD(n_components=96,random_state=28,n_iter=7)
v=normalize(svd.fit_transform(x))
def pack(a):return base64.b64encode(np.round(127*a).astype('int8').tobytes()).decode('ascii')
words=vectorizer.get_feature_names_out()
obj=dict(dim=96,sha256=hashlib.sha256(raw).hexdigest(),words=words.tolist(),terms=pack(normalize(svd.components_.T)),documents=pack(v))
(d/'lsa.json.gz.tmp').write_bytes(gzip.compress(json.dumps(obj,separators=(',',':')).encode(),mtime=0))
(d/'lsa.json.gz.tmp').replace(d/'lsa.json.gz')
print(x.shape,svd.explained_variance_ratio_.sum(),obj['sha256'])
