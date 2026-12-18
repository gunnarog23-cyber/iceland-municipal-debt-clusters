# Skuldaþróun íslenskra sveitarfélaga og íbúasamsetning

*English summary at the end.*

**Spurning.** Hvernig tengist skuldaþróun 62 sveitarfélaga á Íslandi frá 2012,
þegar ný sveitarstjórnarlög (nr. 138/2011) tóku gildi, íbúasamsetningu þeirra:
stærð, fólksfjölgun, aldurssamsetningu, hlutfalli erlendra ríkisborgara og
kynjahlutfalli?

**Nálgun í einni setningu.** Sveitarfélög eru klasagreind eftir
íbúasamsetningu, skuldaþróun borin saman milli klasa og síðan athugað frá hinni
hliðinni með því að klasagreina skuldaferlana sjálfa.

## Helstu niðurstöður

1. **Mikil skuldsetning finnst nær eingöngu í bæjum og þéttbýli, en þéttbýli
   þýðir ekki endilega miklar skuldir.** Þegar sveitarfélögum er skipt eftir
   ferli skuldahlutfalls (2012–2025) eru 14 af 15 í skuldsettasta hópnum í
   íbúaklasanum *Towns & urban*. Samt fara skiptingarnar tvær lítið saman í
   heild (adjusted Rand index 0,03): mörg þéttbýlissveitarfélög eru með litlar
   eða miðlungs skuldir.
2. **Towns & urban bera þyngstu skuldabyrðina.** Árið 2025 er miðgildi
   skuldahlutfalls þeirra (heildarskuldir og skuldbindingar / tekjur, A-hluti)
   1,07, á móti 0,43 og 0,66 í hinum klösunum tveimur. Hlutfall þeirra lækkaði
   úr 1,16 (2012) í um 0,9 (2016) en hefur hækkað aftur síðan, og raunskuldir á
   íbúa hafa hækkað um 44% frá 2016. Skuldir hafa því vaxið hraðar en tekjur
   síðustu ár.
3. **Munurinn milli klasa er til staðar allt tímabilið.** Hann er marktækur
   2012 (Kruskal-Wallis p = 0,024), 2018 (p = 0,010) og 2025 (p = 0,016).
4. **Íbúasamsetning ein og sér skýrir skuldaferla illa.** Klasaskiptingin er
   veik (silhouette um 0,24) og niðurstöðurnar lýsa mynstri, ekki orsökum:
   þéttbýli er frábrugðið dreifbýli á marga vegu (þjónusta, innviðir,
   fjárfestingarsaga) sem ekki eru í þessum gögnum.

![Miðgildi skuldahlutfalls eftir íbúaklösum, 2012–2025](figures/Debt_Ratio_median_&_IQR.png)
*Miðgildi skuldahlutfalls (A-hluti) eftir íbúaklösum, skyggt bil = fjórðungaspönn (IQR).*

![Skuldaferlaklasar og íbúaklasar](figures/trajectory_vs_population_clusters.png)
*Skuldaferlaklasar (vinstri) og hvernig sveitarfélög í þeim skiptast á íbúaklasa (hægri).*

## Gögn

| Heimild | Innihald | Notað í |
|---|---|---|
| Hagstofa Íslands, PxWeb-tafla **MAN04208** | Mannfjöldi 1. janúar eftir sveitarfélagi, kyni, aldri og ríkisfangi, 1998–2026 | Íbúabreytur |
| Samband íslenskra sveitarfélaga, [ársreikningar (pivot-skrá)](https://www.samband.is/arsreikningar) | Ársreikningar allra sveitarfélaga, A-hluti og A+B, 2002–2025 | Tekjur, skuldir, skuldahlutfall |
| Hagstofa Íslands, **VIS01000** | Vísitala neysluverðs | Raunvirði á verðlagi 2025 |

Gögn Hagstofu Íslands eru birt undir [CC BY 4.0](https://statice.is/publications/open-data-access)
og hráu svörin fylgja í `data/raw/hagstofa/`. Excel-skrár Sambandsins fylgja ekki
(enginn skýr endurnotaskilmáli fannst). `python -m src.fetch_finance` sækir þær aftur og
slóð og sha256 hverrar skrár eru í `data/raw/samband/*/*.source.json`.

- **Eining:** 62 núverandi sveitarfélög, á mörkum ársins 2026. Fyrrverandi
  sveitarfélög eru þegar lögð saman við núverandi arftaka í báðum heimildum og
  sameiningalistinn er sannreyndur í kóða. Sjá
  [docs/municipality_mapping.md](docs/municipality_mapping.md).
- **Tímabil:** 2012–2025.
- **Skilgreining skulda:** **A-hluti** (starfsemi sem er fjármögnuð með
  skatttekjum) er aðalmælikvarðinn. **A+B** (með veitum, höfnum og
  félagslegu húsnæði o.fl.) er notað í næmnigreiningu. Ástæðan er sú að B-hluti
  endurspeglar einkum hvaða fyrirtæki sveitarfélag á.
- **Skuldahlutfall** = heildarskuldir og skuldbindingar / heildartekjur. Þetta
  er *ekki* lögbundna skuldaviðmiðið sem EFS fylgist með: það miðast við A+B og
  dregur m.a. frá hluta lífeyrisskuldbindinga og handbært fé. Niðurstöður fyrir
  A-hluta segja ekkert um hvort 150% reglan sé uppfyllt.
- **Raunvirði** á verðlagi 2025: efnahagsliðir eru verðleiðréttir með VNV í
  desember, rekstrarliðir með meðaltali ársins.

Ákvarðanir um gagnagæði (nánar í [docs/finance_data.md](docs/finance_data.md)
og [docs/analysis_decisions.md](docs/analysis_decisions.md); þau skjöl eru á ensku):

- Tjörneshreppur 2012 er settur sem vantandi gildi (efnahagsreikningur stemmir ekki í heimildinni).
- Ársreikninga Skorradalshrepps vantar fyrir 2014–2018; bilið er brúað með línulegri brúun (interpolation) eingöngu í klasagreiningu skuldaferla.
- Grindavík var rýmd í nóvember 2023. Frá 2024 er íbúasnið hennar frá 2023 notað og fólksfjölgun þau ár sett sem vantandi.

## Aðferð

### 1. Klasagreining eftir íbúasamsetningu

**Breytur** (meðaltal áranna 2023–2025 fyrir hvert sveitarfélag):

| Breyta | Merking |
|---|---|
| `log_population` | Stærð (lógaritmi, því íbúafjöldi er frá um 40 upp í yfir 130.000) |
| `growth_5y_annualised` | Árleg fólksfjölgun að meðaltali yfir fimm ár |
| `foreign_share` | Hlutfall íbúa með erlent ríkisfang |
| `share_0_15` | Hlutfall 0–15 ára |
| `share_67_plus` | Hlutfall 67 ára og eldri |
| `men_per_100_women` | Kynjahlutfall (karlar á hverjar 100 konur) |

`mean_age` og `dependency_ratio` var sleppt vegna sterkrar fylgni við
`share_67_plus` (Spearman um 0,9 og 0,75). Annars hefði aldursvíddin fengið
aukið vægi í fjarlægðarbundinni aðferð.

**Kvörðun:** `RobustScaler` (miðgildi og fjórðungaspönn), svo að fáein mjög
lítil sveitarfélög með öfgagildi þjappi ekki kvarða allra hinna saman.

**Útlagar:** Árneshreppur (um 40 íbúar) og Fljótsdalshreppur (öfgafullt
kynjahlutfall) voru ekki notaðir við að mata líkanið en fengu klasa eftir á með
`predict`. Þegar þeir voru með myndaði k = 4 klasa með aðeins þeim tveimur.

**Val á fjölda klasa:** K-means fyrir k = 2–8, borið saman með elbow-mynd og
silhouette-gildum. k = 3 var valið. Silhouette um 0,24 er veikt: sveitarfélögin
mynda samfellu frekar en skýrt aðgreinda hópa og klasana ber að lesa sem
gagnlega einföldun. k = 2 gaf lítillega hærra silhouette (0,26) en var
ekki valið. k=2 gefur aðeins hærra silhouette (0,26 á móti 0,24), en k=3 skilur vaxtarsvæðin frá hinum, og gildið fellur skarpt við k=4.
silhouette 0,49, en aðeins vegna þess að 7 örsmáir hreppar voru skildir frá
öllum hinum. Það eru útlagaáhrif, ekki raunveruleg uppbygging.

| Klasi | Fjöldi | Einkenni |
|---|---|---|
| **Towns & urban** (bæir og þéttbýli) | 34 | Stærri, fleiri börn |
| **Stagnant rural** (dreifbýli í stöðnun) | 12 | Lítil, engin fjölgun, elst |
| **Growth, foreign labour** (vaxtarsvæði, erlent vinnuafl) | 16 | Mest fjölgun, um 26% erlendir ríkisborgarar, fleiri karlar en konur, lægst hlutfall 67+ |

(Fjöldinn tekur með sveitarfélögin tvö sem fengu klasa eftir á: Árneshreppur fór í
Stagnant rural og Fljótsdalshreppur í Growth, foreign labour. Við mötun var skiptingin 34/11/15.)

![Val á k: elbow og silhouette](figures/k_selection.png)
![Íbúasnið hvers klasa](figures/cluster_profiles.png)

### 2. Skuldir eftir klösum yfir tíma

Fyrir hvern klasa er reiknað miðgildi og fjórðungaspönn skuldahlutfalls og
raunskulda á íbúa, 2012–2025. Miðgildi er notað því fá stór sveitarfélög
ráða meðaltalinu.

**Próf.** Kruskal-Wallis milli klasanna þriggja árin 2012, 2018 og 2025, og
síðan pöruð Mann-Whitney U-próf fyrir 2025 með Bonferroni-leiðréttingu (×3).
Óstikuð próf voru valin því hóparnir eru litlir og hlutföllin skekkt.

| Ár | Kruskal-Wallis p (A-hluti) |
|---|---|
| 2012 | 0,024 |
| 2018 | 0,010 |
| 2025 | 0,016 |

Pöruð próf, 2025 (p eftir Bonferroni; áhrifastærð r er rank-biserial
fylgni, frá −1 til 1, og neikvætt r þýðir að fyrri hópurinn er með hærra skuldahlutfall):

| Par | A-hluti p | A-hluti r | A+B p | A+B r |
|---|---|---|---|---|
| Towns vs Growth | 0,045 | −0,43 | 0,116 | −0,37 |
| Towns vs Rural | 0,096 | −0,42 | 0,031 | −0,50 |
| Rural vs Growth | ≈ 1 | 0,09 | 0,709 | 0,27 |

![Raunskuldir á íbúa eftir klösum](figures/Median_liabilities_per_capita_&_IQR.png)

### 3. Athugun frá hinni hliðinni: klasagreining skuldaferla

K-means (evklíðsk fjarlægð, ókvarðað) á ferli skuldahlutfalls hvers
sveitarfélags 2012–2025, k = 3:

| Skuldaferlaklasi | Fjöldi | Skuldahlutfall |
|---|---|---|
| Lágt | 23 | um 0,3–0,4 allt tímabilið |
| Miðlungs | 24 | um 0,8–0,95 |
| Hátt, lækkandi | 15 | úr 1,66 í 1,21 (miðgildi) |

Með evklíðskri fjarlægð ræðst klasaskiptingin aðallega af *stigi* skulda, síður af lögun ferlanna.

Í samanburði við íbúaklasana er heildarsamræmið nálægt tilviljun (adjusted
Rand index 0,03). En skuldsettasti klasinn er nær allur þéttbýli: 14 af 15 eru
í Towns & urban (Fisher's exact test, gagnlíkindahlutfall 18,9, p = 0,0007).
Þar sem aðeins eitt sveitarfélag utan þéttbýlis er í þeim klasa er
öryggisbil gagnlíkindahlutfallsins mjög breitt. Örugg túlkun er að mjög
skuldsett sveitarfélag sé *mun líklegra* til að vera þéttbýli, ekki nákvæmur margfaldari.

## Næmnigreining

- **A+B í stað A-hluta:** Towns & urban eru áfram með hæsta hlutfallið og
  áhrifastærðir haldast svipaðar (|r| um 0,4–0,5). Hvaða par nær p < 0,05
  víxlast milli skilgreininga, sem búast má við með hópum af stærðinni 12–34.
  Niðurstaðan byggir því á **samræmdri stefnu og stærð áhrifanna**, ekki á
  einstöku p-gildi. Með A+B lækkar miðgildi þéttbýlisins úr um 1,4 í 1,0 á
  tímabilinu. Hugsanleg skýring, sem ekki er prófuð hér, er niðurgreiðsla
  skulda í B-hluta fyrirtækjum.
- **Útlagar:** tvö minnstu eða öfgafyllstu sveitarfélögin voru ekki notuð við
  mötun (sjá Aðferð) og útlagaskiptingunni við k = 2 var hafnað.

![Skuldahlutfall eftir klösum, A+B](figures/Debt_ratio_A+B.png)

## Takmarkanir

- **Veik klasauppbygging** (silhouette um 0,24): mörk milli klasa eru óskýr og
  sum sveitarfélög gætu allt eins átt heima í næsta klasa.
- **Fáar og mjög misstórar einingar.** 62 sveitarfélög, frá um 40 upp í yfir
  130.000 íbúa. Litlir hópar þýða lítið tölfræðilegt afl og í litlum
  sveitarfélögum hreyfa fáir einstaklingar hlutföllin mikið.
- **Tjörneshreppur 2012** er settur sem vantandi gildi. Með upprunalega,
  rangfærða gildinu (2,13) verður Kruskal-Wallis fyrir 2012 ómarktækt
  (p = 0,063), svo niðurstaðan fyrir 2012 er viðkvæm fyrir einu litlu sveitarfélagi.
- **Íbúabreytur eru mældar í lok tímabilsins** (2023–2025) en bornar saman við
  skuldir frá 2012. Samsetning hefur breyst sums staðar, einkum í vaxtarklasanum.
- **Skuldahlutfall er ekki skuldaviðmið**, og niðurstöður fyrir A-hluta segja ekkert um 150% hámarkið í lögum.
- **Grindavík** er útlagi í fjárhagsgögnum frá 2023 vegna rýmingarinnar.
- **Fylgni, ekki orsakasamband.** Þéttbýli er frábrugðið dreifbýli hvað varðar
  þjónustu, innviði og fjárfestingarsögu; ekkert af því er í líkaninu.

## Endurgerð greiningarinnar

```bash
pip install -r requirements.txt
python -m src.fetch_population          # Hagstofa PxWeb -> data/raw/ (aldrei yfirskrifað)
python -m src.build_population_features # -> data/processed/
python -m src.fetch_finance             # Ársreikningar Sambandsins -> data/raw/samband/<dags>/
python -m src.fetch_cpi                 # VNV frá Hagstofu (VIS01000) -> data/raw/hagstofa/
python -m src.build_finance_panel       # -> data/processed/finance_*.csv
python -m pytest -q
```

Síðan er `notebooks/01_eda.ipynb` keyrð úr möppunni `notebooks/`.

| Skrá | Innihald |
|---|---|
| `data/processed/population_long.csv.gz` | Fjöldi: sveitarfélag × ár × aldur × kyn × ríkisfang |
| `data/processed/population_features.csv` | Ein lína á sveitarfélag og ár: mannfjöldi, aldurshlutföll, framfærsluhlutfall, miðgildi/meðalaldur, hlutfall erlendra, fjölgun, landshluti |
| `data/processed/population_features_adjusted.csv` | Sama, en íbúasnið Grindavíkur frá 2023 notað fyrir 2024–2026 |
| `data/processed/finance_long.csv.gz` | Liðir ársreikninga: ár × sveitarfélag × fyrrverandi eining × A/A+B × liður (þús. kr.) |
| `data/processed/finance_panel.csv` | Ein lína á sveitarfélag, ár og hluta (`A`, `AB`): tekjur, skuldir, skuldahlutfall, fjárhæðir á íbúa (einnig á verðlagi 2025), gæðaflögg |

Hrá gögn eru vistuð ásamt fyrirspurn eða slóð, tíma og gátsummu og eru aldrei yfirskrifuð.

```
data/raw/        óbreytt svör frá API ásamt fyrirspurninni sem gaf þau
data/processed/  afleiddar töflur (endurgeranlegar úr hráum gögnum með src/)
src/             endurnýtanlegur kóði (niðurhal, þáttun, smíði breyta)
tests/           prófanir á gagnaferlinu
notebooks/       greining
figures/         myndir í þessu README
docs/            gagnaheimildir og greiningarákvarðanir
```

## Næstu skref

- Bera K-means saman við stigskipta klasagreiningu (hierarchical) og Gaussian mixture models.
- Sýna klasana á PCA- eða UMAP-vörpun og á Íslandskorti.
- Klasagreina skuldaferla eftir *lögun* (t.d. dynamic time warping eða
  stöðluðum ferlum), ekki aðeins stigi.
- Bæta við lögbundnu skuldaviðmiði úr skýrslum EFS og endurtaka samanburðinn.

## English summary

This project asks how the debt development of Iceland's 62 municipalities since
2012 relates to their population structure. Municipalities were clustered with
K-means (k = 3, `RobustScaler`) on size, growth, age profile, share of foreign
citizens and sex ratio: **Towns & urban** (34), **Stagnant rural** (12) and
**Growth, foreign labour** (16). The cluster structure is weak (silhouette
about 0.24), so the clusters simplify a continuum.

Towns & urban have the highest debt ratio (total liabilities / revenue,
A-part): a median of 1.07 in 2025 against 0.43 and 0.66 in the other
clusters. The difference is significant in 2012, 2018 and 2025
(Kruskal-Wallis). Clustering the debt trajectories themselves puts 14 of the 15
most indebted municipalities in the Towns & urban cluster, but overall the two
groupings barely agree (ARI 0.03): many towns have low debt. Results hold
broadly for A+B. The debt ratio used here is not the statutory debt benchmark
(skuldaviðmið), and the findings describe patterns, not causes.
