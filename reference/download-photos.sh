#!/bin/bash
# Downloads the public domain and openly licensed reference images listed in
# reference/photos.md into reference/photos/ (gitignored). Rights-reserved
# images are link-only and are NOT in this list.
# Run from the project folder:  bash reference/download-photos.sh
cd "$(dirname "$0")" || exit 1
mkdir -p photos
ok=0; fail=0
while IFS=$'\t' read -r id url; do
  [ -z "$id" ] && continue
  out="photos/$id.jpg"
  if [ -s "$out" ]; then echo "have $id"; ok=$((ok+1)); continue; fi
  if curl -fsSL -m 60 -A "ptarmigan-class-research/0.1" -o "$out" "$url"; then
    echo "got  $id"; ok=$((ok+1))
  else
    echo "FAIL $id  $url"; rm -f "$out"; fail=$((fail+1))
  fi
  sleep 1
done <<'LIST'
P02	https://www.helveticarchives.ch/getimage.aspx?veid=741170&deid=10&sqnznr=1&width=1000&klid=9
P03	https://www.helveticarchives.ch/getimage.aspx?veid=478121&deid=10&sqnznr=1&width=1000&klid=9
P05	https://www.helveticarchives.ch/getimage.aspx?veid=479494&deid=10&sqnznr=1&width=1000&klid=9
P08	https://www.helveticarchives.ch/getimage.aspx?veid=477268&deid=10&sqnznr=1&width=1000&klid=9
P09	https://www.helveticarchives.ch/getimage.aspx?veid=477270&deid=10&sqnznr=1&width=1000&klid=9
P10	https://www.helveticarchives.ch/getimage.aspx?veid=1002894&deid=10&sqnznr=1&width=1000&klid=9
P11	https://www.helveticarchives.ch/getimage.aspx?veid=479723&deid=10&sqnznr=1&width=1000&klid=9
P12	https://www.helveticarchives.ch/getimage.aspx?veid=479725&deid=10&sqnznr=1&width=1000&klid=9
P13	https://www.helveticarchives.ch/getimage.aspx?veid=479726&deid=10&sqnznr=1&width=1000&klid=9
P21	https://iiif.micr.io/ZMdEh/full/^1024,538/0/default.webp
P24	https://www.helveticarchives.ch/getimage.aspx?veid=477635&deid=10&sqnznr=1&width=1000&klid=9
M01	http://gallica.bnf.fr/iiif/ark:/12148/btv1b6928544s/f1/full/1500,/0/native.jpg
M02	https://gallica.bnf.fr/iiif/ark:/12148/btv1b6928542z/f1/full/1500,/0/native.jpg
M03	https://gallica.bnf.fr/iiif/ark:/12148/btv1b6928534d/f1/full/1500,/0/native.jpg
M04a	https://gallica.bnf.fr/iiif/ark:/12148/btv1b6928541j/f1/full/1500,/0/native.jpg
M04b	https://gallica.bnf.fr/iiif/ark:/12148/btv1b6928535t/f1/full/1500,/0/native.jpg
M04c	https://gallica.bnf.fr/iiif/ark:/12148/btv1b69285404/f1/full/1500,/0/native.jpg
M05a	https://gallica.bnf.fr/iiif/ark:/12148/btv1b69285330/f1/full/1500,/0/native.jpg
M05b	https://gallica.bnf.fr/iiif/ark:/12148/btv1b69285367/f1/full/1500,/0/native.jpg
M05c	https://gallica.bnf.fr/iiif/ark:/12148/btv1b69285382/f1/full/1500,/0/native.jpg
M06a	https://gallica.bnf.fr/iiif/ark:/12148/btv1b6928537n/f1/full/1500,/0/native.jpg
M06b	https://gallica.bnf.fr/iiif/ark:/12148/btv1b6928539g/f1/full/1500,/0/native.jpg
M07	http://gallica.bnf.fr/iiif/ark:/12148/btv1b6928543c/f1/full/1500,/0/native.jpg
M08	https://gallica.bnf.fr/iiif/ark:/12148/btv1b53084567k/f1/full/1500,/0/native.jpg
M14	https://www.helveticarchives.ch/getimage.aspx?veid=1672797&deid=10&sqnznr=1&width=1000&klid=9
M16	https://www.helveticarchives.ch/getimage.aspx?veid=162932&deid=10&sqnznr=1&width=1000&klid=9
M54	http://opac.nebis.ch/thumb_zb/7/400017820_001869504_tn_001869505.jpg
R01	https://live.staticflickr.com/65535/48777610991_e04997fefa_b.jpg
R02	https://live.staticflickr.com/65535/48800889727_c797a4118d_b.jpg
R03	https://live.staticflickr.com/65535/48803391328_2ee27a41d7_b.jpg
R04	https://live.staticflickr.com/65535/48803406173_300b0d3775_b.jpg
R05	https://live.staticflickr.com/65535/48777803662_07e24f9324_b.jpg
R06	https://live.staticflickr.com/65535/48777037223_40bcb90395_b.jpg
R07	https://live.staticflickr.com/65535/48777403591_639e616fd8_b.jpg
R08	https://live.staticflickr.com/65535/48846562568_76a72a4d89_b.jpg
R09	https://live.staticflickr.com/65535/48829028358_3dc60e9863_b.jpg
R10	https://live.staticflickr.com/65535/48828244557_053cab5d98_b.jpg
R11	https://live.staticflickr.com/65535/51483715808_5d2c5151a5_b.jpg
R12	https://live.staticflickr.com/65535/48794089793_4d6aed1fc7_b.jpg
R13	https://live.staticflickr.com/65535/53568741446_2ab8a8bd16_b.jpg
R14	https://live.staticflickr.com/65535/49442544256_4e3ae2ea98_b.jpg
R15	https://live.staticflickr.com/65535/49448453082_16f3f564a8_b.jpg
R16	https://live.staticflickr.com/65535/51315713912_80dbac56c1_b.jpg
R17	https://live.staticflickr.com/65535/50496885172_bf8a20b4f9_b.jpg
R25	https://live.staticflickr.com/3476/3845603570_7d2f208de7_b.jpg
R26	https://live.staticflickr.com/8213/8375658599_4f3cdef0a4_b.jpg
R32	https://live.staticflickr.com/4454/37944559236_fe0fea9b04_b.jpg
R33	https://live.staticflickr.com/4468/37834267192_20119aa9fb_b.jpg
R34	https://live.staticflickr.com/1947/31987709428_87aa8a7480_b.jpg
R39	https://live.staticflickr.com/65535/50757480003_f5f02a7b79_b.jpg
R44	https://www.refuges.info/photos_points/42879-originale.jpeg
R45	https://www.refuges.info/photos_points/42883-originale.jpeg
R46	https://www.refuges.info/photos_points/38362-originale.jpeg
R57	https://live.staticflickr.com/6170/6160513036_eddd9faf0e_b.jpg
R58	https://live.staticflickr.com/5717/21277443232_e1597aa98d_b.jpg
R59	https://live.staticflickr.com/8054/29842418512_e0888b2809_b.jpg
R60	https://live.staticflickr.com/65535/51233794999_258a6c04d4_b.jpg
R80	https://live.staticflickr.com/65535/48777273843_a0e06011e1_b.jpg
LIST
echo "Done: $ok downloaded, $fail failed."
