"""Brands the catalogue lacked and how their autoevolution pages map to models; read by autoevo_new_models.py."""
# dataset brand -> (catalogue name, country)
BRANDS = {'AC': ('AC', 'Велика Британія'), 'ALPINE': ('Alpine', 'Франція'), 'ARIEL': ('Ariel', 'Велика Британія'), 'ARO': ('ARO', 'Румунія'),
 'ARTEGA': ('Artega', 'Німеччина'), 'AURUS': ('Aurus', 'Росія'), 'BRISTOL': ('Bristol', 'Велика Британія'), 'BUFORI': ('Bufori', 'Малайзія'),
 'BUGATTI': ('Bugatti', 'Франція'), 'CATERHAM': ('Caterham', 'Велика Британія'), 'DATSUN': ('Datsun', 'Японія'), 'DONKERVOORT': ('Donkervoort', 'Нідерланди'),
 'DR MOTOR': ('DR', 'Італія'), 'EAGLE': ('Eagle', 'США'), 'FISKER': ('Fisker', 'США'), 'FSO': ('FSO', 'Польща'),
 'GORDON MURRAY Automotive': ('Gordon Murray', 'Велика Британія'), 'GTA Motor': ('GTA', 'Іспанія'), 'HINDUSTAN': ('Hindustan', 'Індія'),
 'HOLDEN': ('Holden', 'Австралія'), 'INEOS': ('Ineos', 'Велика Британія'), 'KOENIGSEGG': ('Koenigsegg', 'Швеція'), 'KTM': ('KTM', 'Австрія'),
 'Karma': ('Karma', 'США'), 'LIGHTYEAR': ('Lightyear', 'Нідерланди'), 'Lucid Motors': ('Lucid', 'США'), 'MARUSSIA': ('Marussia', 'Росія'),
 'MAYBACH': ('Maybach', 'Німеччина'), 'MORGAN': ('Morgan', 'Велика Британія'), 'OLDSMOBILE': ('Oldsmobile', 'США'), 'PAGANI': ('Pagani', 'Італія'),
 'PANOZ': ('Panoz', 'США'), 'PERODUA': ('Perodua', 'Малайзія'), 'PLYMOUTH': ('Plymouth', 'США'), 'Pininfarina': ('Pininfarina', 'Італія'),
 'QOROS': ('Qoros', 'Китай'), 'RIMAC': ('Rimac', 'Хорватія'), 'RIVIAN': ('Rivian', 'США'), 'SALEEN': ('Saleen', 'США'),
 'SAMSUNG': ('Renault Samsung', 'Південна Корея'), 'SANTANA': ('Santana', 'Іспанія'), 'SPYKER': ('Spyker', 'Нідерланди'), 'TVR': ('TVR', 'Велика Британія'),
 'VinFast': ('VinFast', "В'єтнам"), 'WIESMANN': ('Wiesmann', 'Німеччина'), 'Zenvo': ('Zenvo', 'Данія')}
# catalogue brand | pattern on the lower-case page name | model | body   (first match wins; no match = page left out)
T = """AC|ace\\b|Ace|cabrio
AC|aceca|Aceca|coupe
Alpine|a ?110|A110|coupe
Ariel|atom|Atom|cabrio
Ariel|nomad|Nomad|cabrio
ARO|\\b10\\b|10|crossover
ARO|\\b24\\b|24|crossover
Artega|\\bgt\\b|GT|coupe
Artega|scalo|Scalo|coupe
Aurus|senat|Senat|sedan
Bristol|blenheim|Blenheim|coupe
Bristol|fighter|Fighter|coupe
Bristol|bullet|Bullet|cabrio
Bufori|mk i|MK I|cabrio
Bufori|v6i|V6i|cabrio
Bufori|la joya|La Joya|coupe
Bufori|geneva|Geneva|sedan
Bugatti|eb 110|EB110|coupe
Bugatti|veyron|Veyron|coupe
Bugatti|chiron|Chiron|coupe
Bugatti|divo|Divo|coupe
Bugatti|centodieci|Centodieci|coupe
Bugatti|voiture noire|La Voiture Noire|coupe
Bugatti|mistral|W16 Mistral|cabrio
Bugatti|bolide|Bolide|coupe
Caterham|.|Seven|cabrio
Datsun|go\\+|GO+|minivan
Datsun|\\bgo\\b|GO|hatch
Datsun|mi-do|mi-DO|hatch
Datsun|on-do|on-DO|sedan
Donkervoort|d8|D8|cabrio
DR|dr ?1\\b|DR1|crossover
DR|dr ?2\\b|DR2|hatch
DR|dr ?5\\b|DR5|crossover
DR|citycross|CityCross|crossover
Eagle|premier|Premier|sedan
Eagle|summit wagon|Summit Wagon|minivan
Eagle|summit|Summit|sedan
Eagle|talon|Talon|coupe
Fisker|karma|Karma|sedan
Fisker|ocean|Ocean|crossover
FSO|polonez|Polonez|liftback
FSO|prima|Prima|sedan
Gordon Murray|t\\.33|T.33|coupe
Gordon Murray|t\\.50|T.50|coupe
GTA|spano|Spano|coupe
Hindustan|ambassador|Ambassador|sedan
Hindustan|pushpak|Trekker|crossover
Hindustan|ranger|Ranger|crossover
Holden|commodore|Commodore|sedan
Holden|statesman|Caprice|sedan
Holden|caprice|Caprice|sedan
Holden|\\bute\\b|Ute|pickup
Holden|crewman|Crewman|pickup
Holden|monaro|Monaro|coupe
Holden|adventra|Adventra|wagon
Holden|barina spark|Barina Spark|hatch
Holden|barina|Barina|hatch
Holden|astra|Astra|hatch
Holden|vectra|Vectra|sedan
Holden|cruze|Cruze|sedan
Holden|captiva|Captiva|crossover
Holden|epica|Epica|sedan
Holden|malibu|Malibu|sedan
Holden|trax|Trax|crossover
Holden|rodeo|Rodeo|pickup
Holden|jackaroo|Jackaroo|crossover
Holden|frontera|Frontera|crossover
Holden|zafira|Zafira|minivan
Holden|tigra|Tigra|cabrio
Holden|combo|Combo|van
Ineos|grenadier|Grenadier|crossover
Koenigsegg|agera|Agera|coupe
Koenigsegg|regera|Regera|coupe
Koenigsegg|cc8s|CC8S|coupe
Koenigsegg|ccxr?\\b|CCX|coupe
Koenigsegg|ccr|CCR|coupe
Koenigsegg|gemera|Gemera|coupe
Koenigsegg|jesko|Jesko|coupe
Koenigsegg|one:1|One:1|coupe
KTM|x-bow|X-Bow|cabrio
Karma|revero|Revero|sedan
Lightyear|lightyear 0|0|liftback
Lucid|\\bair\\b|Air|sedan
Lucid|gravity|Gravity|crossover
Marussia|b1|B1|coupe
Marussia|b2|B2|coupe
Maybach|\\b57\\b|57|sedan
Maybach|\\b62|62|sedan
Maybach|landaulet|62|sedan
Morgan|aero ?max|AeroMax|coupe
Morgan|aero|Aero 8|cabrio
Morgan|3 wheeler|3 Wheeler|cabrio
Morgan|4/4|4/4|cabrio
Morgan|plus 4|Plus Four|cabrio
Morgan|plus four|Plus Four|cabrio
Morgan|plus six|Plus Six|cabrio
Morgan|plus 8|Plus 8|cabrio
Morgan|roadster|Roadster|cabrio
Oldsmobile|alero|Alero|sedan
Oldsmobile|aurora|Aurora|sedan
Oldsmobile|bravada|Bravada|crossover
Oldsmobile|intrigue|Intrigue|sedan
Oldsmobile|silhouette|Silhouette|minivan
Pagani|zonda|Zonda|coupe
Pagani|huayra|Huayra|coupe
Pagani|imola|Imola|coupe
Pagani|utopia|Utopia|coupe
Panoz|esperante|Esperante|coupe
Panoz|avezzano|Avezzano|coupe
Panoz|roadster|Roadster|cabrio
Perodua|alza|Alza|minivan
Perodua|aruz|Aruz|crossover
Perodua|axia|Axia|hatch
Perodua|bezza|Bezza|sedan
Perodua|myvi|Myvi|hatch
Plymouth|voyager|Voyager|minivan
Plymouth|breeze|Breeze|sedan
Plymouth|laser|Laser|coupe
Plymouth|neon|Neon|sedan
Pininfarina|battista|Battista|coupe
Pininfarina|b95|B95|cabrio
Qoros|\\b3\\b|3|sedan
Qoros|\\b5\\b|5|crossover
Rimac|nevera|Nevera|coupe
Rivian|r1s|R1S|crossover
Rivian|r1t|R1T|pickup
Saleen|s7|S7|coupe
Renault Samsung|sm ?3|SM3|sedan
Renault Samsung|sm ?5|SM5|sedan
Renault Samsung|sm ?7|SM7|sedan
Santana|ps 10|PS-10|crossover
Santana|300|300/350|crossover
Spyker|c8|C8|coupe
Spyker|c12|C12|coupe
TVR|cerbera|Cerbera|coupe
TVR|chimaera|Chimaera|cabrio
TVR|griffith|Griffith|cabrio
TVR|sagaris|Sagaris|coupe
TVR|t350|T350|coupe
TVR|tamora|Tamora|cabrio
TVR|tuscan|Tuscan|coupe
VinFast|vf 8|VF 8|crossover
VinFast|vf 9|VF 9|crossover
Wiesmann|mf4|MF4|coupe
Wiesmann|mf5|MF5|coupe
Zenvo|st1|ST1|coupe
Zenvo|ts1|TS1|coupe
Zenvo|tsr|TSR-S|coupe
Zenvo|aurora|Aurora|coupe"""
