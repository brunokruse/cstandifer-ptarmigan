"""Canopy height in today's Swiss forest near Col de Balme, from the FOEN/BAFU NFI lidar vegetation height model (S294).

Reads the 2021 tile (0.5 m, LERC compressed: needs rasterio, not the Homebrew GDAL) for the NE quarter of the core box,
takes the tallest value in each 10 m cell, keeps cells inside the 2023 Swiss forest mask, and reports percentiles by
ground height. Run with a Python that has rasterio. Writes the numbers that went into
research/findings/2026-12-03-tree-heights.json. Uses a DEM dump made by gdal_translate from core_10m.tif (path below).
"""
import rasterio, numpy as np, json
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds, transform
from PIL import Image
R='/Users/caitlinstandifer/Desktop/ptarmigan/'
u="/vsicurl/https://data.geo.admin.ch/ch.bafu.landesforstinventar-vegetationshoehenmodell_lidar/landesforstinventar-vegetationshoehenmodell_lidar_2021/landesforstinventar-vegetationshoehenmodell_lidar_2021_2056.tif"
b=transform_bounds('EPSG:32632','EPSG:2056',342911,5096980,346911,5100980)
with rasterio.open(u) as ds:
    w=from_bounds(*b,ds.transform).round_offsets().round_lengths()
    a=ds.read(1,window=w); T=ds.window_transform(w); nd=ds.nodata
a=np.where((a==nd)|~np.isfinite(a),np.nan,a)
k=20; H=(a.shape[0]//k)*k; W=(a.shape[1]//k)*k
blk=np.nanmax(a[:H,:W].reshape(H//k,k,W//k,k),axis=(1,3))
rows,cols=np.mgrid[0:H//k,0:W//k]
xs=T.c+(cols*k+k/2)*T.a; ys=T.f+(rows*k+k/2)*T.e
ux,uy=transform('EPSG:2056','EPSG:32632',xs.ravel(),ys.ravel()); ux=np.array(ux); uy=np.array(uy)
f=np.array(Image.open(R+'world/exports/vegetation/2023_ch_forest_core_10m.png'))>0
dem=np.fromfile(R.replace('ptarmigan/','')+'x',dtype=np.float32) if False else None
import subprocess
dem=np.fromfile('/private/tmp/claude-501/-Users-caitlinstandifer-Desktop-ptarmigan/7265f529-34a0-49ff-9046-edc8c12e30c5/scratchpad/bafu/dem.bin',dtype=np.float32).reshape(800,800)
c=((ux-338911)//10).astype(int); r=((5100980-uy)//10).astype(int)
ok=(c>=0)&(c<800)&(r>=0)&(r<800)
h=blk.ravel()
inF=np.zeros_like(ok); inF[ok]=f[r[ok],c[ok]]
z=np.full(h.shape,np.nan); z[ok]=dem[r[ok],c[ok]]
dist=np.hypot(ux-342911,uy-5098980)
out={}
def st(m,name):
    v=h[m&np.isfinite(h)&(h>=2)]  # cells with something at least 2 m tall
    allv=h[m&np.isfinite(h)]
    out[name]={"cells_10m":int(allv.size),"share_with_veg_2m_plus":round(float(v.size/max(allv.size,1)),2),
      "p25":round(float(np.percentile(v,25)),1),"median":round(float(np.median(v)),1),"p75":round(float(np.percentile(v,75)),1),"p90":round(float(np.percentile(v,90)),1)}
st(inF,"all Swiss forest in box")
for lo,hi in [(0,1700),(1700,1900),(1900,2100),(2100,9999)]: st(inF&(z>=lo)&(z<hi),f"forest {lo}-{hi} m")
st(inF&(dist<1500),"forest within 1.5 km of the col")
print(json.dumps(out,indent=1))
json.dump(out,open('/private/tmp/claude-501/-Users-caitlinstandifer-Desktop-ptarmigan/7265f529-34a0-49ff-9046-edc8c12e30c5/scratchpad/vhm/heights.json','w'),indent=1)
