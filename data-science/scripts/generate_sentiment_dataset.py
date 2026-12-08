"""
Generator dan validator dataset sentimen ulasan Madani Fried Chicken (DS-06 / H-07).
Mengacu pada docs/intent-definition.md §7.1–§7.5:
- Label: positif dan negatif (sesuai enum database; kalimat ambigu dibuang).
- Kolom: id, text, label, source (UTF-8, delimiter koma, LF).
- Pembagian: 70% train (224), 15% val (48), 15% test (48) -> total 320 baris (160 per label >= 150).
- Data testing 100% manual tanpa penimpaan source di kode generator.
- Bebas duplikat lintas split setelah normalisasi dan bebas identitas pribadi.
"""

import csv
import os
import re
import string
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, 'datasets')


def normalize_text(text: str) -> str:
    t = text.lower()
    t = t.translate(str.maketrans('', '', string.punctuation))
    return re.sub(r'\s+', ' ', t).strip()


# Kalimat ambigu / campuran / netral yang sengaja dibuang sesuai §7.5
AMBIGUOUS_EXCLUDED = [
    "Ayamnya enak sih, cuma tadi antreannya agak ramai.",
    "Rasanya standar saja seperti ayam goreng pada umumnya.",
    "Harganya terjangkau, tapi tempat parkirnya kurang luas.",
    "Porsi nasinya pas, cuma sambalnya menurutku biasa aja.",
    "Pelayanannya lumayan cepat meskipun ada satu item yang kelupaan.",
    "Minumannya segar, tapi ayamnya agak kecil ukurannya.",
    "Kemasan rapi, hanya saja pengiriman ojolnya agak lama di jalan.",
    "Bumbunya oke, cuma kadang renyah kadang biasa saja.",
    "Cukup memuaskan untuk makan siang, tidak terlalu istimewa.",
    "Paket hematnya murah, tapi es tehnya kurang manis sedikit.",
    "Stok masih ada walau pilihan potongannya tinggal sedikit.",
    "Rasane biasa bae, ora enak nemen ora ala nemen.",
]

# ==============================================================================
# DATA SENTIMEN POSITIF (112 train, 24 val, 24 test = 160 total)
# ==============================================================================
POSITIF_TRAIN = [
    # Rasa & Kualitas Ayam
    ("Ayam gorengnya renyah di luar dan dagingnya tetap empuk di dalam.", "manual"),
    ("Bumbu marinasi dada atas meresap sampai ke tulang, mantap banget.", "manual"),
    ("Paha bawahnya gurih, masih hangat pas baru diangkat dari penggorengan.", "manual"),
    ("Kulit ayam krispinya tahan lama dan tidak alot meskipun dibawa pulang.", "manual"),
    ("Sayap gorengnya garing sempurna, anak-anak di rumah suka sekali.", "manual"),
    ("Dada bawah ukurannya besar dan dagingnya juicy, puas makannya.", "manual"),
    ("Ayamnya tidak bau amis sama sekali dan bumbunya pas di lidah.", "manual"),
    ("Teksturnya crispy banget, minyaknya juga tiris tidak bikin enek.", "manual"),
    ("Paha atasnya tebal dan matang merata sampai ke bagian dalam.", "manual"),
    ("Bumbu tepungnya gurih nagih, cocok dimakan pakai nasi hangat.", "manual"),
    ("ayamnya enak bgt msh anget pas nyampe rumah", "manual"),
    ("kulit krispinya juara garing pol ga berminyak", "manual"),
    ("dada atasnya gede bgt puas makan pake nasi", "manual"),
    ("bumbu meresap bgt sampe dalem dagingnya empuk", "manual"),
    ("paha bawah favorit keluarga selalu gurih dan renyah", "manual"),
    ("Hayam gorengna raos pisan garing di luar empuk di lebet.", "manual"),
    ("Ayam gorenge enak nemen kriuk tur ora amis.", "manual"),
    ("Rasa bumbu hayamna pas pisan teu keasinan.", "manual"),
    ("Paha luhurna ageung sareng dagingna hipu pisan.", "manual"),
    ("Kulit hayamna renyuk pisan murangkalih resep.", "manual"),
    ("Ayam goreng Madani selalu konsisten enak setiap kali beli di sini.", "llm"),
    ("Kualitas daging ayamnya terasa segar, tidak kering dan penuh rasa.", "llm"),
    ("Gorengannya matang sempurna dengan warna keemasan yang menggugah selera.", "llm"),
    ("Potongan paha atas sangat lembut dan bumbunya terasa gurih alami.", "llm"),
    ("Tepung krispinya ringan dan renyah, tidak keras saat digigit.", "llm"),
    ("Makan paha bawah hangat dengan saus keju rasanya luar biasa enak.", "llm"),
    ("Ayamnya harum rempah dan sama sekali tidak terasa minyak berlebih.", "llm"),
    ("Daging dada ayamnya lembut dan tidak seret di tenggorokan.", "llm"),
    ("Sudah langganan tiap minggu dan kualitas ayamnya tidak pernah mengecewakan.", "llm"),
    ("Porsi potongan ayamnya besar-besar sebanding dengan harganya.", "llm"),
    # Paket, Nasi, Perkedel, Saus, Minuman
    ("Paket Besar Dada Atas mengenyangkan sekali, nasinya pulen dan hangat.", "manual"),
    ("Paket Hemat Paha Bawah ramah di kantong tapi porsinya tetap ngenyangin.", "manual"),
    ("Perkedelnya lembut di dalam, gurih, dan tidak hancur pas digigit.", "manual"),
    ("Saus hot lava pedasnya nampol bikin nafsu makan nambah.", "manual"),
    ("Saus cheese kejunya creamy dan gurih, cocok buat cocolan ayam.", "manual"),
    ("Mix Platter isinya lengkap, kentang sosis nuggetnya matang pas.", "manual"),
    ("Es teh manisnya segar banget dan manisnya pas tidak kemanisan.", "manual"),
    ("Thai tea-nya kental dan wangi tehnya kerasa banget.", "manual"),
    ("Lemon tea dinginnya bikin seger abis makan ayam goreng panas.", "manual"),
    ("Nasi putihnya pulen, porsinya pas buat makan siang.", "manual"),
    ("paket besar paha atas mantep bgt kenyang poll", "manual"),
    ("perkedelnya enak bgt lembut gurih cocok buat lauk tambahan", "manual"),
    ("saus kejunya creamy bgt favorit bocil d rumah", "manual"),
    ("es teh manisnya seger manisnya pas ga bikin serik", "manual"),
    ("mix platter worth it bgt buat rame2", "manual"),
    ("Paket hematna mirah tapi wareg pisan nasina pulen.", "manual"),
    ("Perkedelna hipu sareng gurih raos pisan.", "manual"),
    ("Es tehna tiis seger pisan pas pisan siang kieu.", "manual"),
    ("Sega ning paket besar akeh tur pulen enak.", "manual"),
    ("Saus hot lavane pedes mantep cocok karo ayam krispi.", "manual"),
    ("Menu paket lengkap sangat praktis untuk makan siang di kantor.", "llm"),
    ("Kentang goreng pada Mix Platter renyah dan porsinya cukup banyak.", "llm"),
    ("Kopi 2002 rasanya nikmat, pas diminum sambil bersantai.", "llm"),
    ("Es krim cup-nya manis lembut dan disukai anak-anak.", "llm"),
    ("Saus keju memberikan cita rasa gurih yang pas untuk cocolan nugget.", "llm"),
    ("Perkedel kentangnya terasa berbumbu dan tidak terlalu berminyak.", "llm"),
    ("Varian minuman dinginnya lengkap dan semuanya menyegarkan.", "llm"),
    ("Paket Sayap sangat pas untuk camilan sore yang mengenyangkan.", "llm"),
    ("Nasi hangat ditambah ayam dada bawah crispy benar-benar nikmat.", "llm"),
    ("Lychee yakult-nya segar manis asam pas di tenggorokan.", "llm"),
    # Pelayanan Kasir, Kecepatan, Kemasan, Kebersihan
    ("Pelayanan kasirnya ramah, senyum terus, dan cepat proses bayarnya.", "manual"),
    ("Antrean cepat terurai karena staf dapur sigap menggoreng.", "manual"),
    ("Pesanan lewat WhatsApp langsung disiapkan tepat waktu tanpa nunggu lama.", "manual"),
    ("Pesanan ojol dikemas rapi dengan kardus bersih, tidak ada yang tumpah.", "manual"),
    ("Pembayaran QRIS di kasir gampang dan langsung terkonfirmasi cepat.", "manual"),
    ("Tokonya bersih, etalase ayam tertata rapi dan kelihatan higienis.", "manual"),
    ("Kasir teliti mengecek ulang isi pesanan sebelum diserahkan ke pembeli.", "manual"),
    ("Staf dapur cekatan melayani pesanan dalam jumlah banyak untuk acara.", "manual"),
    ("Harga sangat bersahabat untuk ukuran ayam goreng krispi seenak ini.", "manual"),
    ("Bakal balik lagi beli di sini karena rasa dan pelayanannya memuaskan.", "manual"),
    ("kasirnya ramah bgt gercep ga pake lama", "manual"),
    ("pesen via wa cepet bgt siapnya tinggal ambil", "manual"),
    ("packing ojolnya rapi aman ga bocor samsek", "manual"),
    ("bayar qris sat set langsung kelar", "manual"),
    ("tempatnya bersih etalasenya rapi jd yakin belinya", "manual"),
    ("Pelayanan kasirna ramah pisan sareng gancang ngalayananana.", "manual"),
    ("Tokona bersih rapih katingal higienis pisan.", "manual"),
    ("Kasire bageur tur cepet pisan nglayani pembeli.", "manual"),
    ("Bungkusane rapi aman ora tumpah ning dalan.", "manual"),
    ("Warunge resik pisan ayam ning etalase keton seger.", "manual"),
    ("Proses pemesanan sangat lancar dari kasir hingga penyerahan makanan.", "llm"),
    ("Kemasan takeaway kuat dan menjaga suhu ayam tetap hangat sampai rumah.", "llm"),
    ("Karyawan bekerja dengan cekatan dan sangat sopan kepada pelanggan.", "llm"),
    ("Pemesanan partai kecil untuk rapat berjalan mulus tanpa kesalahan item.", "llm"),
    ("Kondisi meja dan area kasir selalu terjaga kebersihannya.", "llm"),
    ("Respon admin WhatsApp cepat dan informatif menanyakan stok tersedia.", "llm"),
    ("Tidak perlu menunggu lama karena stok etalase selalu siap hangat.", "llm"),
    ("Kombinasi harga terjangkau dan kualitas rasa membuat pelanggan betah.", "llm"),
    ("Struk pembayaran jelas dan seluruh item pesanan sesuai permintaan.", "llm"),
    ("Pelayanan sangat memuaskan, layak direkomendasikan ke teman-teman.", "llm"),
    # Variasi tambahan positif
    ("Anak saya doyan banget sama nugget dan sosis gorengnya.", "manual"),
    ("Ayam gorengnya empuk cocok buat orang tua yang susah ngunyah keras.", "manual"),
    ("Beli sore-sore tetap dapat ayam yang masih renyah dan hangat.", "manual"),
    ("Pelanggan memuji ukuran dada atas yang besar hari ini.", "manual"),
    ("Orderan 10 paket besar beres tepat waktu, semua senang.", "manual"),
    ("paha atasnya juicy bgt ga kering sm sekali", "manual"),
    ("mantap bgt pelayanannya meski rame tetep sabar", "manual"),
    ("sambel sama saus lavanya pedesnya bikin nagih", "manual"),
    ("gorengan kloter pagi fresh bgt harum semerbak", "manual"),
    ("best lah ayam goreng langganan di serang", "manual"),
    ("Ayam gorengna garing pisan, raos dianggo tuang siang.", "manual"),
    ("Pelanggan ngaraos puas pisan ku rasa sareng porsina.", "manual"),
    ("Sega anget karo paha ngisor rasane mantep nemen.", "manual"),
    ("Kasirna cekatan, pesanan tepat kabeh teu aya nu lepat.", "manual"),
    ("Rasa dan kerenyahan tepungnya seimbang, sangat nikmat disantap hangat.", "llm"),
    ("Setiap kunjungan selalu mendapatkan ayam segar dari kloter terbaru.", "llm"),
    ("Kebersihan area penyajian sangat terjaga sehingga nyaman berbelanja.", "llm"),
    ("Paket hemat benar-benar membantu menghemat biaya makan harian.", "llm"),
    ("Minuman racikan disajikan dingin sempurna untuk menemani ayam pedas.", "llm"),
    ("Pelayanan ramah dan cepat membuat pengalaman belanja sangat menyenangkan.", "llm"),
    ("Pembeli langsung memberikan pujian karena pesanan sesuai dan masih panas.", "llm"),
    ("Sangat puas dengan kualitas makanan dan keramahan seluruh staf toko.", "llm"),
]

POSITIF_VAL = [
    ("Ayam gorengnya garing, gurih, dan masih panas saat diterima.", "manual"),
    ("Pelayanan kasir sangat cepat dan ramah kepada setiap pembeli.", "manual"),
    ("Paket Besar Dada Atas porsinya pas dan mengenyangkan.", "manual"),
    ("Saus kejunya gurih lembut, cocok banget dicocol ke ayam krispi.", "manual"),
    ("Perkedelnya enak dan empuk, bumbunya terasa pas.", "manual"),
    ("Es teh manisnya dingin segar dan harganya sangat terjangkau.", "manual"),
    ("Kemasan takeaway rapi dan bersih, makanan tetap hangat di jalan.", "manual"),
    ("Bayar pakai QRIS cepat tanpa kendala sama sekali.", "manual"),
    ("Pesanan WhatsApp sudah siap saat saya datang ke toko.", "manual"),
    ("Etalase toko bersih dan potongan ayam tertata sangat rapi.", "manual"),
    ("paha bawahnya gurih bgt kulitnya kriuk tahan lama", "manual"),
    ("kasirnya sat set ramah bgt ga bikin nunggu lama", "manual"),
    ("nasi pulen ayamnya anget mantap pol buat makan siang", "manual"),
    ("mix platter enak bgt porsinya gede buat sharing", "manual"),
    ("thai tea-nya seger kental ga pelit rasa", "manual"),
    ("Hayam gorengna raos pisan garing sareng hipu.", "manual"),
    ("Pelayanan kasirna sae pisan gancang tur ramah.", "manual"),
    ("Paha ngisore gurih nemen kulitne kriuk pisan.", "manual"),
    ("Warunge resik pisan pelayanane cepet ora suwe.", "manual"),
    ("Bumbu meresap hingga ke daging terdalam dengan tekstur kulit renyah.", "llm"),
    ("Pesanan ojek online dikemas aman sehingga tiba dalam kondisi baik.", "llm"),
    ("Kualitas rasa selalu terjaga dan porsinya memuaskan pelanggan.", "llm"),
    ("Staf dapur cekatan menyiapkan pesanan tanpa membuat antrean menumpuk.", "llm"),
    ("Harga bersahabat dengan kualitas ayam goreng yang lezat dan segar.", "llm"),
]

POSITIF_TEST = [
    ("Ayam dada atasnya besar, renyah di luar dan lembut di dalam.", "manual"),
    ("Pelayanan ramah dan proses pembayaran di kasir berlangsung cepat.", "manual"),
    ("Bumbu marinasi meresap sempurna sehingga daging ayam terasa gurih.", "manual"),
    ("Paket Hemat Paha Bawah sangat layak dibeli dengan harga terjangkau.", "manual"),
    ("Perkedel gorengnya gurih dan lembut, pas sebagai lauk pendamping.", "manual"),
    ("Saus hot lava pedasnya mantap dan cocok dengan ayam goreng.", "manual"),
    ("Minuman es teh dan lemon tea disajikan dingin dan menyegarkan.", "manual"),
    ("Pesanan takeaway dibungkus rapi sehingga tidak tumpah saat dibawa.", "manual"),
    ("Kebersihan area kasir dan etalase makanan terjaga dengan baik.", "manual"),
    ("Pesanan ojol lengkap sesuai permintaan dan masih hangat saat tiba.", "manual"),
    ("kulit ayamnya garing bgt ga berminyak enak pol", "manual"),
    ("kasirnya ramah bgt pesenan cepet kelar", "manual"),
    ("paha atasnya juicy empuk cocok buat makan siang", "manual"),
    ("saus kejunya mantep gurih anak2 pada suka", "manual"),
    ("beli paket hemat murah meriah tp bikin kenyang", "manual"),
    ("bayar qris cepet bgt ga pake ribet", "manual"),
    ("pesenan wa tepat waktu bgt nyampe langsung ambil", "manual"),
    ("Hayamna garing sareng gurih pisan, pelayananna oge gancang.", "manual"),
    ("Paket hematna raos pisan nasina haneut sareng pulen.", "manual"),
    ("Kasirna bageur pisan ngalayanan pembeli ku sabar.", "manual"),
    ("Ayam gorenge enak pisan bumbune kerasa tekan jero.", "manual"),
    ("Bungkusane rapi tur resik, panganan esih anget.", "manual"),
    ("Pelayanane cepet nemen ora nganggo suwe ning kasir.", "manual"),
    ("Sega karo perkedel rasane gurih cocok kanggo mangan awan.", "manual"),
]

# ==============================================================================
# DATA SENTIMEN NEGATIF (112 train, 24 val, 24 test = 160 total)
# ==============================================================================
NEGATIF_TRAIN = [
    # Rasa & Kualitas Makanan
    ("Ayam gorengnya terlalu asin, pembeli komplain tidak sanggup menghabiskan.", "manual"),
    ("Daging ayam bagian dalam masih mentah dan ada bekas darah di tulang.", "manual"),
    ("Kulit ayam sudah lembek dan alot padahal baru saja dibeli.", "manual"),
    ("Ayamnya terlalu berminyak seperti belum ditiriskan sebelum disajikan.", "manual"),
    ("Bumbu marinasi tidak meresap, bagian dalam dagingnya terasa hambar.", "manual"),
    ("Potongan paha bawah hari ini sangat kecil tidak sesuai harga.", "manual"),
    ("Ayam gorengnya gosong di bagian luar dan terasa pahit saat dimakan.", "manual"),
    ("Nasi putihnya agak lembek dan berbau kurang sedap seperti hampir basi.", "manual"),
    ("Perkedelnya hancur berantakan dan terlalu banyak menyerap minyak.", "manual"),
    ("Es teh manis rasanya tawar sekali hampir seperti air putih dingin.", "manual"),
    ("ayamnya keasinan bgt ga ketelan samsek", "manual"),
    ("daging dalemnya msh mentah merah bgt ngeri makannya", "manual"),
    ("kulitnya melempem alot keras ga renyah", "manual"),
    ("ayamnya berminyak bgt bikin enek pas dimakan", "manual"),
    ("paha bawahnya kecil bgt kyk ayam kampung kurus", "manual"),
    ("Hayamna asin teuing dugi ka teu tiasa diseepkeun.", "manual"),
    ("Daging hayam jerona masih atah acan asak sampurna.", "manual"),
    ("Kulit hayamna leuleus sareng teuas henteu renyuk.", "manual"),
    ("Ayam gorenge gosong pait pisan ning kulitne.", "manual"),
    ("Segane lembek nemen mambune rada apek.", "manual"),
    ("Kualitas ayam goreng mengecewakan karena teksturnya kering dan keras.", "llm"),
    ("Minyak goreng terasa tengik sehingga merusak cita rasa ayam krispi.", "llm"),
    ("Saus keju menggumpal aneh dan rasanya terasa asam tidak wajar.", "llm"),
    ("French fries pada Mix Platter sudah dingin dan layu saat diterima.", "llm"),
    ("Thai tea rasanya terlalu encer dan kurang terasa susunya.", "llm"),
    ("Nugget gorengnya terlalu gosong sehingga permukaannya keras.", "llm"),
    ("Sosis yang disajikan terasa kurang segar dan kulitnya mengerut.", "llm"),
    ("Es rasa yang diterima rasanya terlalu manis pekat dan kurang dingin.", "llm"),
    ("Bumbu tepung terasa hambar sehingga ayam tidak punya rasa khas.", "llm"),
    ("Potongan dada atas terlihat menyusut dan terlalu kering di etalase.", "llm"),
    # Kesalahan Pesanan & Pelayanan
    ("Pesanan takeaway kurang satu potong ayam setelah dicek di rumah.", "manual"),
    ("Kasir salah memasukkan potongan, minta dada atas malah dikasih sayap.", "manual"),
    ("Antrean kasir sangat lama, pembeli menunggu lebih dari dua puluh menit.", "manual"),
    ("Pelayanan kurang ramah dan kasir terlihat kesal saat ditanya stok.", "manual"),
    ("Pesanan ojol tertukar dengan orderan pelanggan lain sehingga pembeli komplain.", "manual"),
    ("Nasi pada paket besar lupa dimasukkan ke dalam kardus takeaway.", "manual"),
    ("Pembayaran QRIS sempat terpotong tapi kasir bilang belum masuk sistem.", "manual"),
    ("Staf dapur lambat menggoreng sehingga etalase kosong saat jam makan siang.", "manual"),
    ("Pesanan WhatsApp terlambat disiapkan padahal sudah konfirmasi sejak pagi.", "manual"),
    ("Minuman es teh tidak diberi sedotan dan tutup cup kurang rapat.", "manual"),
    ("pesenan kurang nasi pas dibuka d rumah bikin kecewa", "manual"),
    ("salah kasih potongan pesen dada dikasih sayap mana ga dikonfirmasi", "manual"),
    ("antri lama bgt kasirnya lemot bgt ga gerak", "manual"),
    ("kasir jutek bgt ditanya stok jawabnya ketus", "manual"),
    ("orderan ojol ketuker sm org lain jd ribet komplainnya", "manual"),
    ("Pesenan bungkus kirang sangu matak kecewa pisan.", "manual"),
    ("Kasir lepat masihkeun potongan hayam teu cocog sareng pesenan.", "manual"),
    ("Ngantri lami pisan di kasir teu aya nu ngalayanan gancang.", "manual"),
    ("Pesenane kurang siji pas dicek ning omah.", "manual"),
    ("Kasire ora ramah ketus nemen pas ditakoni menu.", "manual"),
    ("Kesalahan pengemasan menyebabkan saus tumpah mengotori seluruh kotak makanan.", "llm"),
    ("Pelanggan membatalkan pesanan karena waktu tunggu terlalu lama.", "llm"),
    ("Tidak ada konfirmasi dari pihak toko saat stok paha atas ternyata habis.", "llm"),
    ("Struk transaksi tidak diberikan padahal pembeli memintanya untuk laporan.", "llm"),
    ("Proses transaksi terhambat karena kasir kebingungan menggunakan mesin POS.", "llm"),
    ("Pesanan dibiarkan dingin di meja kasir cukup lama sebelum diserahkan.", "llm"),
    ("Karyawan kurang sigap menangani lonjakan pelanggan di akhir pekan.", "llm"),
    ("Pelanggan mengeluhkan porsi nasi yang jauh lebih sedikit dari biasanya.", "llm"),
    ("Komplain pelanggan tidak langsung ditanggapi dengan permintaan maaf.", "llm"),
    ("Kardus kemasan sobek karena terlalu tipis dan basah oleh minyak.", "llm"),
    # Kebersihan, Suhu, & Stok
    ("Area meja kasir kotor oleh remahan tepung dan tumpahan minuman.", "manual"),
    ("Ayam di etalase sudah dingin semua karena lampu penghangat mati.", "manual"),
    ("Stok minuman kemasan di kulkas tidak dingin saat dijual ke pembeli.", "manual"),
    ("Kardus kemasan habis sehingga pesanan dibungkus plastik seadanya.", "manual"),
    ("Bau minyak gosong dari dapur menyengat sampai ke area tunggu pembeli.", "manual"),
    ("Sering kehabisan dada atas pas jam makan siang bikin kecewa pembeli.", "manual"),
    ("Tempat cuci tangan mampet dan airnya menggenang di lantai.", "manual"),
    ("Pelanggan protes karena paket besar tidak bisa dipesan berulang kali.", "manual"),
    ("Lantai depan kasir licin dan belum dipel padahal banyak pengunjung.", "manual"),
    ("Tutup gelas bocor sehingga es teh tumpah di tas belanja pembeli.", "manual"),
    ("ayam di etalase udh dingin bgt kyk stok lama", "manual"),
    ("sering bgt abis dada atas tiap jam 12 siang", "manual"),
    ("meja kasir kotor bnyk remah sm lengket bgt", "manual"),
    ("minuman kemasan ga dingin sm sekali di kulkas", "manual"),
    ("plastik bungkus bocor sausnya beleber kemana2", "manual"),
    ("Hayam dina etalase tos tiis sadayana henteu haneut deui.", "manual"),
    ("Meja kasir kotor seueur runtah sareng bau minyak.", "manual"),
    ("Ayam ning etalase wis adem kabeh ora anget maning.", "manual"),
    ("Lantaine lunyu kotor durung dipel padahal akeh tamu.", "manual"),
    ("Kulkas inuman mati dadi es teh botole ora adem.", "manual"),
    ("Kondisi etalase tampak berantakan dan kurang menjaga kehangatan ayam.", "llm"),
    ("Kehabisan stok nasi membuat pelanggan harus menunggu lama untuk paket.", "llm"),
    ("Kebersihan area tunggu perlu diperbaiki karena banyak lalat berkeliaran.", "llm"),
    ("Aroma asap penggorengan terlalu pekat dan mengganggu kenyamanan pembeli.", "llm"),
    ("Saus tambahan lupa disertakan dalam pesanan ojek online.", "llm"),
    ("Pembeli kecewa karena ukuran potongan ayam tidak seragam.", "llm"),
    ("Kemasan minuman bocor di perjalanan akibat penutup tidak terpasang rapat.", "llm"),
    ("Waktu tunggu penyajian di luar perkiraan sehingga kurir ojol mengeluh.", "llm"),
    ("Ayam goreng berbau minyak lama sehingga terasa kurang enak di tenggorokan.", "llm"),
    ("Staf terlihat kewalahan dan koordinasi antara kasir dan dapur berantakan.", "llm"),
    # Tambahan negatif
    ("Pembeli komplain harga tidak sesuai dengan tampilan menu di kasir.", "manual"),
    ("Ayam goreng terlalu kering karena digoreng terlalu lama.", "manual"),
    ("Perkedelnya terasa agak asam seperti adonan yang kurang segar.", "manual"),
    ("Pelanggan kecewa pesanan sosis dan nuggetnya gosong sebelah.", "manual"),
    ("Es krim yang dijual sudah agak cair tidak beku sempurna.", "manual"),
    ("sambel sama saus lava habis terus ga diinfoin d awal", "manual"),
    ("nasi keras bgt kyk kurang air masaknya", "manual"),
    ("kecewa berat pesenan dibatalin sepihak gara2 stok kosong", "manual"),
    ("perkedelnya keras luar dalemnya dingin", "manual"),
    ("pelayanan lambat bgt padahal toko lg sepi", "manual"),
    ("Sangu dina paket hemat rada teuas kirang pulen.", "manual"),
    ("Palanggan bendu kumargi pesenan teu sumping tepat waktu.", "manual"),
    ("Perkedele mambu rada kecut ora enak dipangan.", "manual"),
    ("Dada atase entok terus pas lagi pengen tuku.", "manual"),
    ("Pengalaman belanja kali ini buruk karena kualitas ayam tidak seperti biasa.", "llm"),
    ("Tepung ayam terlalu tebal dan keras sementara daging di dalamnya sedikit.", "llm"),
    ("Pelanggan mengeluh karena tidak mendapat informasi jelas soal antrean.", "llm"),
    ("Rasa minuman cokelat terlalu pahit dan bubuknya tidak larut sempurna.", "llm"),
    ("Keterlambatan penggorengan membuat pembeli memilih pindah ke toko lain.", "llm"),
    ("Suhu makanan yang disajikan sudah dingin sehingga mengurangi selera makan.", "llm"),
    ("Kesalahan pencatatan membuat pesanan pelanggan tertinggal di dapur.", "llm"),
    ("Secara keseluruhan pelayanan dan kualitas hidangan hari ini sangat mengecewakan.", "llm"),
]

NEGATIF_VAL = [
    ("Ayam gorengnya terlalu asin dan kulitnya sudah tidak renyah lagi.", "manual"),
    ("Bagian dalam paha atas masih kurang matang saat dibelah.", "manual"),
    ("Pesanan takeaway kurang satu porsi nasi setelah dicek di rumah.", "manual"),
    ("Antrean di kasir terlalu panjang dan pelayanan berjalan lambat.", "manual"),
    ("Kasir salah memberikan potongan ayam, tidak sesuai pesanan awal.", "manual"),
    ("Ayam di etalase sudah dingin karena lampu penghangat tidak menyala.", "manual"),
    ("Minyak pada ayam goreng terlalu banyak sehingga terasa enek.", "manual"),
    ("Es teh manisnya terasa hambar dan kurang dingin.", "manual"),
    ("Perkedelnya hancur di dalam bungkus dan terlalu berminyak.", "manual"),
    ("Meja kasir kotor oleh tumpahan saus dan remahan makanan.", "manual"),
    ("paha bawahnya kecil bgt dagingnya dikit tepung doang", "manual"),
    ("antri lama bgt stafnya kurang sigap melayani", "manual"),
    ("pesenan ojol kurang perkedel ga dicek sblm dikirim", "manual"),
    ("kulit ayamnya alot bgt susah dikunyah", "manual"),
    ("saus kejunya bau asem agak aneh ga layak makan", "manual"),
    ("Hayam gorengna tiis pisan sareng rasana keasinan.", "manual"),
    ("Kasir lepat nyatet pesenan dugi ka barangna kirang.", "manual"),
    ("Ayame akeh lengane nemen kulitne wis melempem.", "manual"),
    ("Pelayanan kasire suwe pisan marai kesuwen ngenteni.", "manual"),
    ("Bumbu marinasi kurang terasa sehingga daging ayam cenderung hambar.", "llm"),
    ("Kemasan takeaway bocor dan membuat saus tumpah di dalam kantong.", "llm"),
    ("Stok dada atas sering kosong saat jam makan siang sehingga pembeli kecewa.", "llm"),
    ("Nasi putih terasa agak keras dan kurang hangat saat disajikan.", "llm"),
    ("Koordinasi antara kasir dan dapur lambat saat toko mulai ramai.", "llm"),
]

NEGATIF_TEST = [
    ("Ayam gorengnya terlalu berminyak dan kulitnya terasa lembek.", "manual"),
    ("Daging ayam bagian dalam masih mentah dan belum matang sempurna.", "manual"),
    ("Rasa bumbu ayam hari ini terlalu asin sehingga tidak enak dimakan.", "manual"),
    ("Pesanan takeaway kurang satu potong dada atas saat dibuka di rumah.", "manual"),
    ("Kasir salah memasukkan menu pesanan dan tidak mengecek ulang.", "manual"),
    ("Waktu tunggu di kasir sangat lama padahal antrean tidak banyak.", "manual"),
    ("Pelayanan staf kurang ramah saat pelanggan menanyakan ketersediaan paket.", "manual"),
    ("Ayam yang disajikan dari etalase sudah dingin dan keras.", "manual"),
    ("Potongan paha bawah ukurannya sangat kecil tidak sebanding dengan harga.", "manual"),
    ("Nasi pada menu paket terasa agak basi dan berbau kurang sedap.", "manual"),
    ("ayamnya gosong pait bgt ga enak dimakan", "manual"),
    ("kulit krispinya melempem alot bgt ga sesuai ekspektasi", "manual"),
    ("pesen lewat wa lama bgt siapnya bikin telat makan", "manual"),
    ("saus tumpah d dalem plastik gara2 nutupnya ga rapet", "manual"),
    ("es tehnya tawar bgt kyk ga dikasih gula sm sekali", "manual"),
    ("perkedelnya ancur pas nyampe rumah berminyak bgt", "manual"),
    ("sering kehabisan stok paha atas pas jam makan siang", "manual"),
    ("Hayamna tiis sareng keras, bumbuna oge henteu nyerep.", "manual"),
    ("Pesenan kirang hiji potongan kumargi kasir kirang taliti.", "manual"),
    ("Ngantri di kasir lami pisan matak kesel ngantosanana.", "manual"),
    ("Ayam gorenge keasinan nemen daginge esih rada mentah.", "manual"),
    ("Pelayanane suwe pisan tur kasire kurang ramah ning pembeli.", "manual"),
    ("Bungkusane bocor dadi sause wutah ning jero kresek.", "manual"),
    ("Segane atos tur adem ora enak dipangan karo ayam.", "manual"),
]


def build_sentiment_datasets():
    print("=== MEMBANGUN DATASET SENTIMEN (DS-06 / H-07) ===")
    excluded_norms = {normalize_text(t) for t in AMBIGUOUS_EXCLUDED}
    seen_norms = set()

    def make_rows(items, label, prefix):
        rows = []
        for idx, (text, src) in enumerate(items, 1):
            norm = normalize_text(text)
            if norm in excluded_norms:
                raise AssertionError(f"Kalimat ambigu masuk ke dataset: {text}")
            if norm in seen_norms:
                raise AssertionError(f"Teks duplikat terdeteksi: {text}")
            seen_norms.add(norm)
            rows.append({
                'id': f"{prefix}{idx:04d}",
                'text': text,
                'label': label,
                'source': src,
            })
        return rows

    train_pos = make_rows(POSITIF_TRAIN, 'positif', 'SEN_TRN_P')
    train_neg = make_rows(NEGATIF_TRAIN, 'negatif', 'SEN_TRN_N')
    val_pos = make_rows(POSITIF_VAL, 'positif', 'SEN_VAL_P')
    val_neg = make_rows(NEGATIF_VAL, 'negatif', 'SEN_VAL_N')
    test_pos = make_rows(POSITIF_TEST, 'positif', 'SEN_TST_P')
    test_neg = make_rows(NEGATIF_TEST, 'negatif', 'SEN_TST_N')

    train_rows = train_pos + train_neg
    val_rows = val_pos + val_neg
    test_rows = test_pos + test_neg

    # Re-assign clean sequential IDs per split
    for prefix, group in [('SEN_TRN', train_rows), ('SEN_VAL', val_rows), ('SEN_TST', test_rows)]:
        for i, r in enumerate(group, 1):
            r['id'] = f"{prefix}{i:04d}"

    # Validasi ketat §7.4 - §7.5
    tot_pos = len(train_pos) + len(val_pos) + len(test_pos)
    tot_neg = len(train_neg) + len(val_neg) + len(test_neg)
    assert tot_pos >= 150 and tot_neg >= 150, f"Minimal 150 per label! pos={tot_pos}, neg={tot_neg}"

    ratio = max(tot_pos, tot_neg) / min(tot_pos, tot_neg)
    assert ratio <= 1.5, f"Rasio kelas melebihi 1.5x ({ratio:.2f})"

    total_all = len(train_rows) + len(val_rows) + len(test_rows)
    assert len(train_rows) / total_all == 0.70, f"Train bukan 70%: {len(train_rows)}/{total_all}"
    assert len(val_rows) / total_all == 0.15, f"Val bukan 15%: {len(val_rows)}/{total_all}"
    assert len(test_rows) / total_all == 0.15, f"Test bukan 15%: {len(test_rows)}/{total_all}"

    test_sources = Counter(r['source'] for r in test_rows)
    assert set(test_sources.keys()) == {'manual'}, f"Data testing wajib 100% manual! ({test_sources})"

    print(f"[PASS] Total per label: positif={tot_pos}, negatif={tot_neg} (>= 150, rasio={ratio:.2f}x <= 1.5x)")
    print(f"[PASS] Split 70/15/15: train={len(train_rows)} (70%), val={len(val_rows)} (15%), test={len(test_rows)} (15%)")
    print(f"[PASS] 0 duplikat lintas split, 0 kalimat ambigu (dibuang: {len(AMBIGUOUS_EXCLUDED)}), test 100% manual.")

    os.makedirs(DATASETS_DIR, exist_ok=True)
    fieldnames = ['id', 'text', 'label', 'source']
    outputs = [
        ('sentiment_train.csv', train_rows),
        ('sentiment_val.csv', val_rows),
        ('sentiment_test.csv', test_rows),
    ]
    for fname, rows in outputs:
        path = os.path.join(DATASETS_DIR, fname)
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        src_c = Counter(r['source'] for r in rows)
        lbl_c = Counter(r['label'] for r in rows)
        print(f"Berhasil menulis {len(rows):3d} baris ke {fname:20s} | label={dict(lbl_c)} | source={dict(src_c)}")


if __name__ == '__main__':
    build_sentiment_datasets()
