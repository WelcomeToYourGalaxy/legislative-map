#!/usr/bin/env python3
"""
wire_harvest.py  --  the Global Wire of the Legislative Accountability Map (runs in GitHub Actions)
----------------------------------------------------------------------------------------------------
Two kinds of source feed one shared archive, wire_archive.json, which the map reads:

  1. the RSS feeds of about 190 investigative and accountability outlets (FEEDS below), and
  2. Google News searches in 30 languages for headlines about legislatures: laws and votes, corruption
     and lobbying inquiries, and confidence votes, dissolutions and changes to the rules (LANGS below).

Each item is saved as {"name", "title", "link", "date" (ms), "lang", "iso", "cat"?, "e"?}. "iso" is the country
the headline names; where it names none, it is the outlet's home country or the country edition the story
appeared in, and "e": 1 marks that. Headlines are leads for a reader. Nothing here decides what is true.

No key, account or cost. Deps:  pip install feedparser
"""

import json, os, re, sys, time, html, random, calendar, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import feedparser

FEEDS = [
    ("100Reporters", "https://100r.org/feed/"),
    ("Abzas Media", "https://abzas.org/en/rss.xml"),
    ("African Network of Centers for Investigative Reporting (ANCIR)", "https://investigate.africa/feed"),
    ("Agência Pública", "https://apublica.org/feed/"),
    ("Alqatiba", "https://alqatiba.com/feed/"),
    ("amaBhungane Centre for Investigative Journalism", "https://amabhungane.org/feed/"),
    ("Arab Reporters for Investigative Journalism (ARIJ)", "http://en.arij.net/feed"),
    ("Armando.info", "https://armando.info/feed/"),
    ("atlatszo.hu", "https://atlatszo.hu/feed/"),
    ("Balkan Investigative Reporting Network (BIRN)", "https://birn.eu.com/feed/"),
    ("Bellingcat", "https://www.bellingcat.com/feed"),
    ("Bihus.info", "https://bihus.info/feed"),
    ("Bivol.bg", "https://bivol.bg/feed"),
    ("Bolts", "https://boltsmag.org/feed"),
    ("BudgIT", "https://budgit.org/feed/"),
    ("Byline Times", "https://bylinetimes.com/feed/"),
    ("CAinfo (Centro de Archivo y Acceso a la Información Pública)", "http://cainfo.org.uy/feed"),
    ("Carter Center — Election Standards", "https://electionstandards.cartercenter.org/feed/"),
    ("Center for Investigative Journalism of Montenegro (CIN-CG)", "http://www.cin-cg.me/feed"),
    ("Center for Investigative Journalism of Serbia (CINS)", "https://www.cins.rs/web-stories/feed/"),
    ("Center for Investigative Reporting (CIN)", "https://cin.ba/feed/"),
    ("Center for Investigative Reporting (Reveal)", "https://revealnews.org/feed/"),
    ("Center for Investigative Reporting, Sri Lanka", "https://cir.lk/feed/"),
    ("Center for Public Integrity", "https://publicintegrity.org/feed/"),
    ("Centre for Investigative Journalism Malawi (CIJM)", "https://www.investigative-malawi.org/feed/"),
    ("Centro de Periodismo Investigativo — Puerto Rico", "https://periodismoinvestigativo.com/feed/"),
    ("Centro Latinoamericano de Investigación Periodística (CLIP)", "https://www.elclip.org/feed/"),
    ("Chronicles.Media", "https://chronicles.media/feed/"),
    ("CIPER — Centro de Investigación Periodística", "https://www.ciperchile.cl/feed/"),
    ("Civil Discourse (Joyce Vance)", "https://joycevance.substack.com/feed"),
    ("Coda Media", "https://www.codastory.com/feed/"),
    ("Confidencial", "https://confidencial.digital/feed"),
    ("Congressional Dish (Jennifer Briney)", "https://congressionaldish.com/feed"),
    ("Connectas", "https://www.connectas.org/feed/"),
    ("Context.ro", "https://context.ro/feed/"),
    ("CONVOCA", "https://convoca.pe/rss.xml"),
    ("CORRECTIV", "https://www.correctiv.org/feed"),
    ("Crimean Center for Investigative Journalism", "http://investigator.org.ua/feed"),
    ("CU Sens", "https://cusens.md/ro/feed/"),
    ("Cyprus Investigative Reporting Network (CIReN)", "http://www.ciren.cy/feed"),
    ("Czech Centre for Investigative Journalism", "https://www.investigace.cz/feed/"),
    ("Danwatch", "https://danwatch.dk/en/feed/"),
    ("Data Cameroon", "https://datacameroon.com/feed/"),
    ("DCReport", "https://www.dcreport.org/feed/"),
    ("Declassified UK", "https://www.declassifieduk.org/feed/"),
    ("Direkt36", "http://www.direkt36.hu/en/feed"),
    ("DISCLOSE", "https://disclose.ngo/feed/?lang=en"),
    ("Drop Site News", "https://www.dropsitenews.com/feed"),
    ("El Surtidor", "https://elsurti.com/feed"),
    ("Election Law Blog (Rick Hasen)", "https://electionlawblog.org/?feed=rss2"),
    ("emptywheel (Marcy Wheeler)", "https://emptywheel.net/feed/"),
    ("Environmental Investigative Forum", "https://eiforum.org/feed/"),
    ("Epicentro.TV", "https://epicentro.tv/rss/global.xml"),
    ("Fiquem Sabendo", "https://fiquemsabendo.com.br/rss/"),
    ("Follow the Money", "https://www.ftm.eu/feed"),
    ("Forbidden Stories", "https://forbiddenstories.org/feed/"),
    ("FrontStory / Fundacja Reporterów", "https://frontstory.pl/feed/"),
    ("Fundación Ciudadana Civio", "http://www.civio.es/feed.xml"),
    ("GIJN — Global Investigative Journalism Network", "https://gijn.org/rss"),
    ("Global Reporting Center", "https://globalreportingcentre.org/feed/"),
    ("HETQ — Investigative Journalists of Armenia", "https://hetq.am/en/rss"),
    ("ICIJ — International Consortium of Investigative Journalists", "https://www.icij.org/feed"),
    ("IDL-Reporteros", "https://www.idl-reporteros.pe/feed/"),
    ("inewsource", "https://inewsource.org/feed/"),
    ("Inhlase Centre for Investigative Journalism", "https://inhlase.com/feed/"),
    ("Inkyfada", "https://inkyfada.com/fr/feed/"),
    ("InSight Crime", "https://insightcrime.org/feed/"),
    ("Instituto Prensa y Sociedad (IPYS)", "http://www.ipys.org/rss.xml"),
    ("International Centre for Investigative Reporting (ICIR)", "https://www.icirnigeria.org/feed/"),
    ("Investico", "https://www.platform-investico.nl/feed"),
    ("Investigative Center of Jan Kuciak (ICJK)", "https://www.icjk.sk/rss"),
    ("Investigative Journalism Bureau", "https://ijb.utoronto.ca/feed/"),
    ("Investigative Journalism Center of Moldova", "https://anticoruptie.md/ro/feed"),
    ("Investigative Reporting Denmark", "https://www.ir-d.dk/feed/"),
    ("Investigative Reporting Lab Macedonia", "https://irl.mk/mk/feed/"),
    ("Investigative Reporting Workshop", "http://investigativereportingworkshop.org/feed"),
    ("IStories (Important Stories)", "https://istories.media/rss/all.xml"),
    ("iWatch Africa", "http://iwatchafrica.org/feed/"),
    ("JARING", "https://jaring.id/feed/"),
    ("Just Security", "https://www.justsecurity.org/feed/"),
    ("Kloop Media", "https://kloop.kg/feed/"),
    ("KRIK — Crime and Corruption Reporting Network", "https://www.krik.rs/feed/"),
    ("La Maison des Reporters", "https://lamaisondesreporters.sn/feed/"),
    ("Lighthouse Reports", "https://www.lighthousereports.com/feed/"),
    ("LUPA — Crime and Corruption Reporting Network", "https://lupa.co.me/feed/"),
    ("Mada Masr", "https://www.madamasr.com/en/feed"),
    ("Maka Angola", "https://www.makaangola.org/feed/"),
    ("Makanday", "https://makanday.org/feed/"),
    ("Maldita.es", "https://maldita.es/feed"),
    ("MapLight", "https://www.maplight.org/blog-feed.xml"),
    ("Mexicanos Contra la Corrupción y la Impunidad (MCCI)", "https://contralacorrupcion.mx/feed/"),
    ("Midwest Center for Investigative Reporting", "https://investigatemidwest.org/feed/"),
    ("Mikroskop Media", "https://mikroskopmedia.com/feed/"),
    ("Ministério Público – Amapá", "https://www.mpap.mp.br/rss"),
    ("Ministério Público – Ceará", "https://mpce.mp.br/feed/"),
    ("Ministério Público – Maranhão", "https://www.mpma.mp.br/feed"),
    ("Ministério Público – Paraíba", "https://www.mppb.mp.br/rss"),
    ("MNN Centre for Investigative Journalism", "https://lescij.org/feed/"),
    ("MPDFT (Ministério Público)", "https://www.mpdft.mp.br/portal/index.php?format=feed&type=rss"),
    ("MUSEBA Journalism Project", "https://www.themusebaproject.org/feed/"),
    ("Nashi Groshi (“Our Money”)", "https://nashigroshi.org/feed/"),
    ("Nikolaev Center for Investigative Reporting (NikCIR)", "https://nikcenter.org/feed/"),
    ("Notes on the Crises (Nathan Tankus)", "https://www.crisesnotes.com/rss/"),
    ("OCCRP — Organized Crime & Corruption Reporting Project", "https://www.occrp.org/en/feed"),
    ("openDemocracy", "https://www.opendemocracy.net/rss/"),
    ("Ortak", "https://ortak.org/feed/"),
    ("Oxpeckers", "https://oxpeckers.org/feed/"),
    ("Oštro", "https://ostro.si/feed/"),
    ("Periodismo de Barrio", "https://periodismodebarrio.org/feed/"),
    ("Philippine Center for Investigative Journalism (PCIJ)", "https://pcij.org/feed/"),
    ("Plaza Pública", "https://plazapublica.com.gt/feed/"),
    ("Pod črto", "https://podcrto.si/feed"),
    ("Popular Information (Judd Legum)", "https://popular.info/feed"),
    ("Prachatai", "https://prachatai.com/feed"),
    ("Proekt (The Project)", "https://www.proekt.media/feed/"),
    ("ProPublica", "https://www.propublica.org/feeds/propublica/main"),
    ("Public Herald", "https://publicherald.org/feed/"),
    ("Quinto Elemento Lab", "https://quintoelab.org/feed"),
    ("Rappler / Newsbreak", "https://www.rappler.com/feed/"),
    ("Re:Baltica — Baltic Centre for Investigative Journalism", "https://rebaltica.lv/feed/"),
    ("REFLEKT", "http://reflekt.ch/api/rss-feed"),
    ("REJI-RDC", "https://www.reji-rdc.org/feed/"),
    ("Reporters United", "https://www.reportersunited.gr/feed/"),
    ("Republik", "https://www.republik.ch/feed.xml"),
    ("Repórter Brasil", "https://reporterbrasil.org.br/feed/"),
    ("RISE Moldova", "https://www.rise.md/feed/"),
    ("RISE Project", "http://www.riseproject.ro/feed"),
    ("SCOOP-Macedonia", "http://scoop.mk/feed/"),
    ("Siena", "https://www.siena.lt/blog-feed.xml"),
    ("SIRAJ — Syrian Investigative Reporting for Accountability Journalism", "https://sirajsy.net/ar/feed"),
    ("Slidstvo.info", "https://www.slidstvo.info/feed/"),
    ("Sludge", "https://readsludge.com/rss/"),
    ("Solomon", "https://wearesolomon.com/feed/"),
    ("Studio Monitor", "https://monitori.ge/feed"),
    ("Tansa — Tokyo Investigative Newsroom", "https://en.tansajp.org/rss.xml"),
    ("Temirov Live", "https://www.youtube.com/feeds/videos.xml?channel_id=UCpZtteaL03_LrVORzSfxwZg"),
    ("Texas Observer", "https://www.texasobserver.org/feed/"),
    ("Texty.org.ua — Data Journalism Agency", "http://texty.org.ua/feed.xml"),
    ("The Bristol Cable", "https://thebristolcable.org/feed"),
    ("The Centre for Climate Reporting", "https://climate-reporting.org/feed/"),
    ("The Elephant", "https://www.theelephant.info/feed/"),
    ("The Ferret", "https://www.theferret.scot/latest/rss/"),
    ("The Investigative Desk", "https://investigativedesk.com/feed/"),
    ("The Lever", "https://www.levernews.com/rss/"),
    ("The Marshall Project", "https://www.themarshallproject.org/rss/recent"),
    ("The Public Source", "https://thepublicsource.org/feed"),
    ("The Reporter (Taiwan)", "https://www.twreporter.org/a/rss2.xml"),
    ("The War Horse", "https://thewarhorse.org/feed/"),
    ("Turkmen.News", "https://turkmen.news/feed/"),
    ("Type Investigations", "https://typeinvestigations.org/feed"),
    ("Viewfinder", "https://viewfinder.org.za/feed/"),
    ("Watershed Investigations", "https://watershedinvestigations.com/feed"),
    ("Wisconsin Watch", "https://wisconsinwatch.org/feed/"),
    ("Wole Soyinka Centre for Investigative Journalism", "https://wscij.org/feed/"),
    ("Ziarul de Gardă", "https://www.zdg.md/feed"),
    ("Átlátszó Erdély", "https://atlatszo.ro/feed/"),
]

# ---- significance: big-picture momentum vs small incidents ----
BIG = ["reform","overhaul","sweeping","landmark","historic","nationwide","bill","legislation"," act ",
       "passed","approve","vote","ban","mandate","register","inquiry","probe","investigation","ruling",
       "commission","parliament","congress","senate","assembly","government","federal","billion",
       "crackdown","watchdog","oversight","lawsuit","regulat","directive","referendum","scandal","state capture"]
SMALL = ["councillor","local council","mayor of","resign","quit","stepped down","arrested","charged with",
         "jailed","apolog","expenses claim","affair","girlfriend","boyfriend","wedding","tweeted","gaffe",
         "insult","feud","hospital"," dies","obituary","by-election","personal"]
KW = ["oversight","freedom of information","right to information","foi","anti-corruption","corruption","audit",
      "auditor","electoral commission","watchdog","accountability","transparency","disclosure","lobby","lobbying",
      "register of interests","conflict of interest","asset declaration","whistleblower","rule of law",
      "checks and balances","judicial independence","immunity","parliamentary inquiry","state capture",
      "dark money","campaign finance","reform bill","integrity commission"]
# LEGISLATIVE gate: story must touch the law-making branch (drops pure executive/judicial)
LEG_MUST = ["parliament","parliamentary","congress","senate","senator","assembly","legislat","lawmaker",
            " mp "," mps "," mep ","bill ","bills ","statute","house of representatives","national assembly",
            "chamber of deputies","floor vote","committee","lobbying register","register of interests",
            "campaign finance","freedom of information","transparency law","transparency bill","oversight",
            "whistleblower","bundestag","oireachtas","sejm","knesset","riigikogu"," diet ","duma"]

def sig(t):
    s = " " + t.lower() + " "
    sc = 0
    for w in BIG:   sc += 2 if w in s else 0
    for w in SMALL: sc -= 3 if w in s else 0
    for w in KW:    sc += 1 if w in s else 0
    return sc

def has_leg(t):
    s = " " + t.lower() + " "
    return any(w in s for w in LEG_MUST)

# Language and home country of the outlets above that do not publish in English, or that cover one country.
# An outlet missing here is read as English with no home country.
FEED_INFO = {
    "Abzas Media": ("en", "AZE"), "Agência Pública": ("pt", "BRA"), "Alqatiba": ("ar", "TUN"),
    "amaBhungane Centre for Investigative Journalism": ("en", "ZAF"), "Armando.info": ("es", "VEN"),
    "atlatszo.hu": ("hu", "HUN"), "Bihus.info": ("uk", "UKR"), "Bolts": ("en", "USA"), "BudgIT": ("en", "NGA"),
    "Byline Times": ("en", "GBR"), "CAinfo (Centro de Archivo y Acceso a la Información Pública)": ("es", "URY"),
    "Center for Investigative Reporting (Reveal)": ("en", "USA"), "Center for Public Integrity": ("en", "USA"),
    "Centre for Investigative Journalism Malawi (CIJM)": ("en", "MWI"),
    "Centro de Periodismo Investigativo — Puerto Rico": ("es", "PRI"),
    "CIPER — Centro de Investigación Periodística": ("es", "CHL"), "Civil Discourse (Joyce Vance)": ("en", "USA"),
    "Confidencial": ("es", "NIC"), "Congressional Dish (Jennifer Briney)": ("en", "USA"), "Context.ro": ("ro", "ROU"),
    "CONVOCA": ("es", "PER"), "CORRECTIV": ("de", "DEU"), "CU Sens": ("ro", "MDA"),
    "Czech Centre for Investigative Journalism": ("cs", "CZE"), "DCReport": ("en", "USA"),
    "Declassified UK": ("en", "GBR"), "Direkt36": ("en", "HUN"), "DISCLOSE": ("fr", "FRA"),
    "El Surtidor": ("es", "PRY"), "Election Law Blog (Rick Hasen)": ("en", "USA"),
    "emptywheel (Marcy Wheeler)": ("en", "USA"), "Epicentro.TV": ("es", "PER"), "Fiquem Sabendo": ("pt", "BRA"),
    "FrontStory / Fundacja Reporterów": ("pl", "POL"), "Fundación Ciudadana Civio": ("es", "ESP"),
    "HETQ — Investigative Journalists of Armenia": ("en", "ARM"), "IDL-Reporteros": ("es", "PER"),
    "inewsource": ("en", "USA"), "Inkyfada": ("fr", "TUN"),
    "International Centre for Investigative Reporting (ICIR)": ("en", "NGA"), "Investico": ("nl", "NLD"),
    "Investigative Journalism Center of Moldova": ("ro", "MDA"), "IStories (Important Stories)": ("ru", "RUS"),
    "JARING": ("id", "IDN"), "Just Security": ("en", "USA"), "La Maison des Reporters": ("fr", "SEN"),
    "Mada Masr": ("en", "EGY"), "Maka Angola": ("pt", "AGO"), "Maldita.es": ("es", "ESP"), "MapLight": ("en", "USA"),
    "Mexicanos Contra la Corrupción y la Impunidad (MCCI)": ("es", "MEX"),
    "Midwest Center for Investigative Reporting": ("en", "USA"), "Ministério Público – Amapá": ("pt", "BRA"),
    "Ministério Público – Ceará": ("pt", "BRA"), "Ministério Público – Maranhão": ("pt", "BRA"),
    "Ministério Público – Paraíba": ("pt", "BRA"), "MPDFT (Ministério Público)": ("pt", "BRA"),
    "Nashi Groshi (“Our Money”)": ("uk", "UKR"), "Nikolaev Center for Investigative Reporting (NikCIR)": ("uk", "UKR"),
    "Periodismo de Barrio": ("es", "CUB"), "Philippine Center for Investigative Journalism (PCIJ)": ("en", "PHL"),
    "Plaza Pública": ("es", "GTM"), "Popular Information (Judd Legum)": ("en", "USA"), "Prachatai": ("th", "THA"),
    "Proekt (The Project)": ("ru", "RUS"), "ProPublica": ("en", "USA"), "Public Herald": ("en", "USA"),
    "Quinto Elemento Lab": ("es", "MEX"), "Rappler / Newsbreak": ("en", "PHL"), "REFLEKT": ("de", "CHE"),
    "REJI-RDC": ("fr", "COD"), "Reporters United": ("el", "GRC"), "Republik": ("de", "CHE"),
    "Repórter Brasil": ("pt", "BRA"), "RISE Moldova": ("ro", "MDA"), "RISE Project": ("ro", "ROU"),
    "SIRAJ — Syrian Investigative Reporting for Accountability Journalism": ("ar", "SYR"),
    "Slidstvo.info": ("uk", "UKR"), "Sludge": ("en", "USA"), "Tansa — Tokyo Investigative Newsroom": ("en", "JPN"),
    "Texas Observer": ("en", "USA"), "Texty.org.ua — Data Journalism Agency": ("uk", "UKR"),
    "The Bristol Cable": ("en", "GBR"), "The Ferret": ("en", "GBR"), "The Lever": ("en", "USA"),
    "The Marshall Project": ("en", "USA"), "The Reporter (Taiwan)": ("zh", "TWN"), "The War Horse": ("en", "USA"),
    "Viewfinder": ("en", "ZAF"), "Wisconsin Watch": ("en", "USA"),
    "Wole Soyinka Centre for Investigative Journalism": ("en", "NGA"), "Ziarul de Gardă": ("ro", "MDA"),
}

# ---------------------------------------------------------------------------------------------------
# News searches in the major languages. For each language: the words that name a legislature, which a
# headline must carry to be kept ("gate"), and three searches: laws and votes ("legislation"),
# corruption, lobbying and inquiries ("oversight"), and confidence votes, dissolutions, vetoes and
# changes to the constitution or the election law ("executive"). Each search runs in the country
# editions listed, as (hl, gl, ceid).
# ---------------------------------------------------------------------------------------------------
def _q(body, a, b, c):
    return [("legislation", body + " " + a), ("oversight", body + " " + b), ("executive", body + " " + c)]

LANGS = [
 dict(lang="en", name="English",
      gate=r"parliament|\bcongress|\bsenat|lawmaker|legislat|national assembly|\bmps?\b|house of representatives|house of commons|\bmeps?\b|state assembly|house speaker",
      q=_q('(parliament OR congress OR senate OR "national assembly" OR lawmakers)',
           '(bill OR legislation OR amendment OR "passes law" OR vote)',
           '(corruption OR lobbying OR inquiry OR ethics OR "conflict of interest" OR "asset declaration")',
           '("no-confidence" OR impeachment OR dissolved OR veto OR "constitutional amendment" OR "electoral law")'),
      ed=[("en-US","US","US:en"),("en-GB","GB","GB:en"),("en-IN","IN","IN:en"),("en-NG","NG","NG:en"),("en-KE","KE","KE:en"),
          ("en-ZA","ZA","ZA:en"),("en-PH","PH","PH:en"),("en-AU","AU","AU:en"),("en-CA","CA","CA:en"),("en-PK","PK","PK:en"),
          ("en-GH","GH","GH:en"),("en-UG","UG","UG:en"),("en-MY","MY","MY:en"),("en-SG","SG","SG:en"),("en-IE","IE","IE:en"),
          ("en-NZ","NZ","NZ:en"),("en-TZ","TZ","TZ:en"),("en-ZW","ZW","ZW:en"),("en-ET","ET","ET:en"),("en-BW","BW","BW:en"),
          ("en-NA","NA","NA:en")]),
 dict(lang="es", name="Español",
      gate=r"parlament|congres|senad|diputad|asamblea|legislat|las cortes",
      q=_q('(parlamento OR congreso OR senado OR diputados OR "asamblea nacional")',
           '("proyecto de ley" OR legislación OR reforma OR votación OR aprueba)',
           '(corrupción OR cabildeo OR lobby OR "comisión investigadora" OR ética OR "conflicto de interés" OR "declaración patrimonial")',
           '("moción de censura" OR "juicio político" OR disolución OR veto OR "reforma constitucional" OR "ley electoral")'),
      ed=[("es-419","MX","MX:es-419"),("es-419","AR","AR:es-419"),("es-419","CO","CO:es-419"),("es","ES","ES:es"),
          ("es-419","PE","PE:es-419"),("es-419","CL","CL:es-419"),("es-419","VE","VE:es-419"),("es-419","CU","CU:es-419"),
          ("es-419","US","US:es-419")]),
 dict(lang="fr", name="Français",
      gate=r"parlement|assemblée|sénat|député|législat",
      q=_q('(parlement OR "assemblée nationale" OR sénat OR députés)',
           '("projet de loi" OR "proposition de loi" OR amendement OR vote OR adopte)',
           '(corruption OR lobbying OR "commission d\'enquête" OR déontologie OR "conflit d\'intérêts" OR "déclaration de patrimoine")',
           '("motion de censure" OR destitution OR dissolution OR "révision constitutionnelle" OR "loi électorale")'),
      ed=[("fr","FR","FR:fr"),("fr","BE","BE:fr"),("fr-CA","CA","CA:fr"),("fr","CH","CH:fr"),("fr","SN","SN:fr"),("fr","MA","MA:fr")]),
 dict(lang="pt", name="Português",
      gate=r"parlament|congress|senad|câmara|deputad|assembleia|legislat",
      q=_q('(parlamento OR congresso OR senado OR câmara OR deputados OR "assembleia da república")',
           '("projeto de lei" OR legislação OR emenda OR votação OR aprova)',
           '(corrupção OR lobby OR CPI OR "comissão de inquérito" OR ética OR "conflito de interesses" OR "declaração de bens")',
           '("moção de censura" OR impeachment OR dissolução OR veto OR "emenda constitucional" OR PEC OR "lei eleitoral")'),
      ed=[("pt-BR","BR","BR:pt-419"),("pt-PT","PT","PT:pt-150")]),
 dict(lang="de", name="Deutsch",
      gate=r"bundestag|bundesrat|nationalrat|ständerat|landtag|parlament|abgeordnet",
      q=_q('(Bundestag OR Bundesrat OR Nationalrat OR Landtag OR Parlament OR Abgeordnete)',
           '(Gesetzentwurf OR Gesetz OR Abstimmung OR Novelle OR beschließt)',
           '(Korruption OR Lobbyismus OR Lobbyregister OR Untersuchungsausschuss OR Nebeneinkünfte OR Interessenkonflikt)',
           '(Misstrauensvotum OR Vertrauensfrage OR Auflösung OR Veto OR Verfassungsänderung OR Grundgesetzänderung OR Wahlrecht)'),
      ed=[("de","DE","DE:de"),("de","AT","AT:de"),("de","CH","CH:de")]),
 dict(lang="it", name="Italiano",
      gate=r"parlament|\bcamera\b|senat|deputat|montecitorio|palazzo madama",
      q=_q('(parlamento OR camera OR senato OR deputati OR senatori)',
           '("disegno di legge" OR "proposta di legge" OR emendamento OR voto OR approva OR decreto)',
           '(corruzione OR lobby OR "commissione d\'inchiesta" OR "conflitto di interessi" OR vitalizi OR trasparenza)',
           '(sfiducia OR "voto di fiducia" OR scioglimento OR "riforma costituzionale" OR "legge elettorale" OR premierato)'),
      ed=[("it","IT","IT:it")]),
 dict(lang="nl", name="Nederlands",
      gate=r"\bkamer|parlement|senaat",
      q=_q('("Tweede Kamer" OR "Eerste Kamer" OR parlement OR Kamerleden)',
           '(wetsvoorstel OR wet OR motie OR stemming OR amendement)',
           '(corruptie OR lobby OR enquête OR integriteit OR belangenverstrengeling OR nevenfuncties)',
           '("motie van wantrouwen" OR kabinetsval OR ontbinding OR grondwetswijziging OR kieswet)'),
      ed=[("nl","NL","NL:nl"),("nl","BE","BE:nl")]),
 dict(lang="ru", name="Русский",
      gate=r"парламент|госдум|\bдум[аыеу]\b|совет[а-я]* федерации|депутат|сенатор|мажилис|жогорку|законопроект",
      q=_q('(парламент OR Госдума OR "Совет Федерации" OR депутаты OR сенаторы)',
           '(законопроект OR закон OR поправки OR голосование OR принял)',
           '(коррупция OR лоббизм OR расследование OR "конфликт интересов" OR декларации OR этика)',
           '("вотум недоверия" OR импичмент OR роспуск OR вето OR "поправки в конституцию" OR "избирательный закон")'),
      ed=[("ru","RU","RU:ru"),("ru","UA","UA:ru")]),
 dict(lang="uk", name="Українська",
      gate=r"парламент|\bрад[аиіу]\b|депутат|нардеп|законопро",
      q=_q('(парламент OR "Верховна Рада" OR Рада OR депутати OR нардепи)',
           '(законопроєкт OR закон OR поправки OR голосування OR ухвалила)',
           '(корупція OR лобізм OR розслідування OR "конфлікт інтересів" OR декларації OR НАЗК)',
           '(недовіра OR імпічмент OR розпуск OR вето OR "зміни до конституції" OR "виборчий кодекс")'),
      ed=[("uk","UA","UA:uk")]),
 dict(lang="pl", name="Polski",
      gate=r"\bsejm|senat|parlament|posł|poseł",
      q=_q('(Sejm OR Senat OR parlament OR posłowie OR senatorowie)',
           '("projekt ustawy" OR ustawa OR nowelizacja OR głosowanie OR uchwalił)',
           '(korupcja OR lobbing OR "komisja śledcza" OR "konflikt interesów" OR "oświadczenia majątkowe" OR etyka)',
           '("wotum nieufności" OR weto OR rozwiązanie OR "zmiana konstytucji" OR "kodeks wyborczy" OR "Trybunał Stanu")'),
      ed=[("pl","PL","PL:pl")]),
 dict(lang="cs", name="Čeština",
      gate=r"sněmovn|senát|parlament|poslan",
      q=_q('(Sněmovna OR Senát OR parlament OR poslanci OR senátoři)',
           '("návrh zákona" OR zákon OR novela OR hlasování OR schválila)',
           '(korupce OR lobbing OR "vyšetřovací komise" OR "střet zájmů" OR "majetková přiznání")',
           '(nedůvěra OR veto OR rozpuštění OR "změna ústavy" OR "volební zákon")'),
      ed=[("cs","CZ","CZ:cs")]),
 dict(lang="ro", name="Română",
      gate=r"parlament|deputa|senat",
      q=_q('(Parlament OR "Camera Deputaților" OR Senat OR deputați OR senatori)',
           '("proiect de lege" OR lege OR amendament OR vot OR adoptat)',
           '(corupție OR lobby OR "comisie de anchetă" OR "conflict de interese" OR "declarații de avere" OR integritate)',
           '("moțiune de cenzură" OR suspendare OR dizolvare OR "revizuirea constituției" OR "lege electorală")'),
      ed=[("ro","RO","RO:ro")]),
 dict(lang="hu", name="Magyar",
      gate=r"országgyűlés|parlament|képvisel",
      q=_q('(Országgyűlés OR parlament OR képviselők)',
           '(törvényjavaslat OR törvény OR módosítás OR szavazás OR elfogadta)',
           '(korrupció OR lobbi OR vizsgálóbizottság OR összeférhetetlenség OR vagyonnyilatkozat)',
           '(bizalmatlansági OR feloszlatás OR vétó OR alkotmánymódosítás OR alaptörvény OR választási)'),
      ed=[("hu","HU","HU:hu")]),
 dict(lang="el", name="Ελληνικά",
      gate=r"βουλ|κοινοβο",
      q=_q('(Βουλή OR κοινοβούλιο OR βουλευτές)',
           '(νομοσχέδιο OR νόμος OR τροπολογία OR ψηφοφορία OR ψηφίστηκε)',
           '(διαφθορά OR λόμπι OR "εξεταστική επιτροπή" OR "πόθεν έσχες" OR "σύγκρουση συμφερόντων")',
           '("πρόταση δυσπιστίας" OR "προανακριτική επιτροπή" OR διάλυση OR "συνταγματική αναθεώρηση" OR "εκλογικός νόμος")'),
      ed=[("el","GR","GR:el")]),
 dict(lang="sv", name="Svenska",
      gate=r"riksdag|ledamö",
      q=_q('(riksdagen OR riksdag OR riksdagsledamöter)',
           '(proposition OR lagförslag OR lag OR omröstning OR röstade)',
           '(korruption OR lobbying OR granskning OR jäv OR konstitutionsutskottet OR KU-anmälan)',
           '(misstroendeförklaring OR misstroende OR extraval OR grundlagsändring OR vallag)'),
      ed=[("sv","SE","SE:sv")]),
 dict(lang="tr", name="Türkçe",
      gate=r"tbmm|meclis|milletvekil",
      q=_q('(TBMM OR Meclis OR milletvekili OR milletvekilleri)',
           '("kanun teklifi" OR yasa OR kanun OR oylama OR "kabul edildi")',
           '(yolsuzluk OR lobi OR "araştırma komisyonu" OR "meclis araştırması" OR "mal bildirimi" OR "çıkar çatışması")',
           '(gensoru OR güvensizlik OR fesih OR veto OR "anayasa değişikliği" OR "seçim kanunu")'),
      ed=[("tr","TR","TR:tr")]),
 dict(lang="ar", name="العربية",
      gate=r"برلمان|مجلس النواب|مجلس الشيوخ|مجلس الأمة|مجلس الشعب|مجلس الشورى|النواب|نائب",
      q=_q('(البرلمان OR "مجلس النواب" OR "مجلس الشيوخ" OR "مجلس الأمة" OR النواب)',
           '("مشروع قانون" OR قانون OR تعديل OR تصويت OR يقر)',
           '(فساد OR "لجنة تحقيق" OR "تضارب المصالح" OR "إقرار الذمة المالية" OR الشفافية OR استجواب)',
           '("سحب الثقة" OR "حجب الثقة" OR "حل البرلمان" OR "تعديل دستوري" OR "قانون الانتخابات")'),
      ed=[("ar","EG","EG:ar"),("ar","SA","SA:ar"),("ar","AE","AE:ar"),("ar","LB","LB:ar")]),
 dict(lang="he", name="עברית",
      gate=r"כנסת|ח\"כ",
      q=_q('(הכנסת OR "חברי הכנסת")',
           '("הצעת חוק" OR חוק OR תיקון OR הצבעה OR אושר)',
           '(שחיתות OR שדלנים OR "ועדת חקירה" OR "ניגוד עניינים" OR "ועדת האתיקה")',
           '("אי אמון" OR "פיזור הכנסת" OR "חוק יסוד" OR "חוק הבחירות" OR הדחה)'),
      ed=[("he","IL","IL:he")]),
 dict(lang="hi", name="हिन्दी",
      gate=r"संसद|लोकसभा|लोक सभा|राज्यसभा|राज्य सभा|विधानसभा|विधान सभा|सांसद|विधायक",
      q=_q('(संसद OR लोकसभा OR राज्यसभा OR विधानसभा OR सांसद)',
           '(विधेयक OR बिल OR कानून OR संशोधन OR पारित)',
           '(भ्रष्टाचार OR घोटाला OR जांच OR "संसदीय समिति" OR लॉबिंग OR संपत्ति)',
           '("अविश्वास प्रस्ताव" OR महाभियोग OR भंग OR "संविधान संशोधन" OR "चुनाव कानून" OR निलंबित)'),
      ed=[("hi","IN","IN:hi")]),
 dict(lang="bn", name="বাংলা",
      gate=r"সংসদ|লোকসভা|বিধানসভা|সাংসদ",
      q=_q('(সংসদ OR "জাতীয় সংসদ" OR লোকসভা OR বিধানসভা OR সাংসদ)',
           '(বিল OR আইন OR সংশোধনী OR পাস OR ভোট)',
           '(দুর্নীতি OR তদন্ত OR "সংসদীয় কমিটি" OR লবিং OR সম্পদ)',
           '(অনাস্থা OR অভিশংসন OR বিলুপ্ত OR "সংবিধান সংশোধন" OR "নির্বাচন আইন")'),
      ed=[("bn","BD","BD:bn"),("bn","IN","IN:bn")]),
 dict(lang="ta", name="தமிழ்",
      gate=r"நாடாளுமன்ற|பாராளுமன்ற|மக்களவை|மாநிலங்களவை|சட்டப்பேரவை|சட்டமன்ற",
      q=_q('(நாடாளுமன்றம் OR மக்களவை OR மாநிலங்களவை OR சட்டப்பேரவை OR சட்டமன்றம்)',
           '(மசோதா OR சட்டம் OR திருத்தம் OR நிறைவேற்றம் OR வாக்கெடுப்பு)',
           '(ஊழல் OR விசாரணை OR முறைகேடு OR லஞ்சம்)',
           '("நம்பிக்கையில்லா தீர்மானம்" OR கலைப்பு OR "அரசியலமைப்பு திருத்தம்" OR "தேர்தல் சட்டம்")'),
      ed=[("ta","IN","IN:ta")]),
 dict(lang="te", name="తెలుగు",
      gate=r"పార్లమెంట్|లోక్‌సభ|లోక్ సభ|రాజ్యసభ|అసెంబ్లీ|శాసనసభ|శాసన సభ",
      q=_q('(పార్లమెంట్ OR లోక్‌సభ OR రాజ్యసభ OR అసెంబ్లీ OR శాసనసభ)',
           '(బిల్లు OR చట్టం OR సవరణ OR ఆమోదం OR ఓటింగ్)',
           '(అవినీతి OR విచారణ OR కుంభకోణం OR లంచం)',
           '("అవిశ్వాస తీర్మానం" OR రద్దు OR "రాజ్యాంగ సవరణ" OR "ఎన్నికల చట్టం")'),
      ed=[("te","IN","IN:te")]),
 dict(lang="mr", name="मराठी",
      gate=r"संसद|लोकसभा|राज्यसभा|विधानसभा|विधिमंडळ|विधान परिषद|विधान सभा",
      q=_q('(संसद OR लोकसभा OR राज्यसभा OR विधानसभा OR विधिमंडळ)',
           '(विधेयक OR कायदा OR दुरुस्ती OR मंजूर OR मतदान)',
           '(भ्रष्टाचार OR घोटाळा OR चौकशी OR लाच)',
           '("अविश्वास ठराव" OR बरखास्त OR घटनादुरुस्ती OR "निवडणूक कायदा")'),
      ed=[("mr","IN","IN:mr")]),
 dict(lang="id", name="Bahasa Indonesia",
      gate=r"\bdpr\b|\bmpr\b|\bdpd\b|\bdprd\b|parlemen|legislat|anggota dewan|senayan",
      q=_q('(DPR OR MPR OR DPD OR parlemen OR "anggota dewan")',
           '(RUU OR "rancangan undang-undang" OR undang-undang OR revisi OR paripurna OR disahkan)',
           '(korupsi OR suap OR KPK OR "hak angket" OR pansus OR LHKPN OR gratifikasi)',
           '(pemakzulan OR "mosi tidak percaya" OR "amandemen UUD" OR "UU Pemilu" OR interpelasi)'),
      ed=[("id","ID","ID:id")]),
 dict(lang="ms", name="Bahasa Melayu",
      gate=r"parlimen|dewan rakyat|dewan negara|dewan undangan",
      q=_q('(Parlimen OR "Dewan Rakyat" OR "Dewan Negara" OR "ahli parlimen")',
           '("rang undang-undang" OR RUU OR akta OR pindaan OR diluluskan OR undi)',
           '(rasuah OR SPRM OR siasatan OR "jawatankuasa pilihan" OR "pengisytiharan harta" OR lobi)',
           '("undi tidak percaya" OR pembubaran OR "pindaan perlembagaan" OR "lompat parti" OR "undang-undang pilihan raya")'),
      ed=[("ms","MY","MY:ms")]),
 dict(lang="vi", name="Tiếng Việt",
      gate=r"quốc hội|đại biểu",
      q=_q('("Quốc hội" OR "đại biểu Quốc hội")',
           '("dự án luật" OR "dự thảo luật" OR luật OR "sửa đổi" OR "biểu quyết" OR "thông qua")',
           '("tham nhũng" OR "giám sát" OR "chất vấn" OR "kê khai tài sản")',
           '("miễn nhiệm" OR "bãi nhiệm" OR "sửa đổi Hiến pháp" OR "luật bầu cử" OR "tín nhiệm")'),
      ed=[("vi","VN","VN:vi")]),
 dict(lang="th", name="ไทย",
      gate=r"รัฐสภา|สภาผู้แทน|วุฒิสภา|ส\.ส\.|ส\.ว\.|สภาฯ|ประชุมสภา",
      q=_q('(รัฐสภา OR สภาผู้แทนราษฎร OR วุฒิสภา OR ส.ส. OR ส.ว.)',
           '(ร่างกฎหมาย OR "ร่าง พ.ร.บ." OR กฎหมาย OR ลงมติ OR ผ่านสภา)',
           '(ทุจริต OR คอร์รัปชัน OR ป.ป.ช. OR กรรมาธิการ OR ตรวจสอบ OR บัญชีทรัพย์สิน)',
           '(อภิปรายไม่ไว้วางใจ OR ยุบสภา OR ถอดถอน OR แก้รัฐธรรมนูญ OR กฎหมายเลือกตั้ง)'),
      ed=[("th","TH","TH:th")]),
 dict(lang="zh", name="中文",
      gate=r"人大|立法会|国会|议会|立法院|议员|参议院|众议院|下议院|上议院",
      q=_q('(人大 OR 立法会 OR 国会 OR 议会 OR 立法院)',
           '(法案 OR 草案 OR 立法 OR 修正案 OR 表决 OR 通过)',
           '(腐败 OR 贪污 OR 游说 OR 调查委员会 OR 利益冲突 OR 财产申报)',
           '(不信任案 OR 弹劾 OR 解散 OR 修宪 OR 选举法 OR 否决)'),
      ed=[("zh-CN","CN","CN:zh-Hans")]),
 dict(lang="zh", name="中文",
      gate=r"立法院|立法會|國會|議會|立委|議員|參議院|眾議院|人大",
      q=_q('(立法院 OR 立法會 OR 國會 OR 議會 OR 立委)',
           '(法案 OR 草案 OR 修法 OR 修正案 OR 表決 OR 三讀)',
           '(貪污 OR 貪腐 OR 遊說 OR 調查委員會 OR 利益衝突 OR 財產申報)',
           '(不信任案 OR 彈劾 OR 解散 OR 修憲 OR 選罷法 OR 罷免 OR 否決)'),
      ed=[("zh-TW","TW","TW:zh-Hant"),("zh-HK","HK","HK:zh-Hant")]),
 dict(lang="ja", name="日本語",
      gate=r"国会|衆議院|参議院|衆院|参院|議員|議会",
      q=_q('(国会 OR 衆議院 OR 参議院 OR 国会議員)',
           '(法案 OR 改正案 OR 採決 OR 可決 OR 成立 OR 審議)',
           '(汚職 OR 裏金 OR 政治資金 OR ロビー OR 証人喚問 OR 政倫審 OR 献金)',
           '(不信任決議 OR 不信任案 OR 解散 OR 弾劾 OR 憲法改正 OR 公職選挙法)'),
      ed=[("ja","JP","JP:ja")]),
 dict(lang="ko", name="한국어",
      gate=r"국회|의원|본회의",
      q=_q('(국회 OR 국회의원 OR 본회의)',
           '(법안 OR 개정안 OR 법률안 OR 표결 OR 통과 OR 의결)',
           '(부패 OR 비리 OR 로비 OR 국정조사 OR 이해충돌 OR 재산공개 OR 윤리특위)',
           '(불신임 OR 탄핵 OR 해산 OR 개헌 OR 선거법 OR 거부권)'),
      ed=[("ko","KR","KR:ko")]),
]
LANG_NAMES = {}
for _l in LANGS:
    LANG_NAMES.setdefault(_l["lang"], _l["name"])
LANG_NAMES.update({"bg": "Български", "sr": "Srpski", "sk": "Slovenčina", "mk": "Македонски"})

GL_ISO = {"US":"USA","GB":"GBR","IN":"IND","NG":"NGA","KE":"KEN","ZA":"ZAF","PH":"PHL","AU":"AUS","CA":"CAN","PK":"PAK","GH":"GHA",
          "UG":"UGA","MY":"MYS","SG":"SGP","IE":"IRL","NZ":"NZL","TZ":"TZA","ZW":"ZWE","ET":"ETH","BW":"BWA","NA":"NAM","MX":"MEX",
          "AR":"ARG","CO":"COL","ES":"ESP","PE":"PER","CL":"CHL","VE":"VEN","CU":"CUB","FR":"FRA","BE":"BEL","CH":"CHE","SN":"SEN",
          "MA":"MAR","BR":"BRA","PT":"PRT","DE":"DEU","AT":"AUT","IT":"ITA","NL":"NLD","RU":"RUS","UA":"UKR","PL":"POL","CZ":"CZE",
          "RO":"ROU","HU":"HUN","GR":"GRC","SE":"SWE","TR":"TUR","EG":"EGY","SA":"SAU","AE":"ARE","LB":"LBN","IL":"ISR","IR":"IRN",
          "BD":"BGD","ID":"IDN","VN":"VNM","TH":"THA","CN":"CHN","TW":"TWN","HK":"HKG","JP":"JPN","KR":"KOR"}
# A named legislature places a story even when the headline names no country.
BODIES = [(r"\bbundestag\b", "DEU"), (r"\bknesset\b|הכנסת", "ISR"), (r"\bsejm\w*", "POL"), (r"state duma|госдум", "RUS"),
          (r"lok sabha|rajya sabha|लोकसभा|राज्यसभा|লোকসভা|மக்களவை|లోక్‌సభ", "IND"), (r"\briksdag", "SWE"), (r"\bstorting", "NOR"),
          (r"\bfolketing", "DNK"), (r"\beduskunta", "FIN"), (r"\boireachtas|\bdáil\b|\bseanad\b", "IRL"),
          (r"verkhovna rada|верховн\w+ рад", "UKR"), (r"\bwestminster\b|house of lords", "GBR"), (r"capitol hill|u\.s\. senate|u\.s\. house", "USA"),
          (r"tweede kamer|eerste kamer", "NLD"), (r"\bseimas\b", "LTU"), (r"\bsaeima\b", "LVA"), (r"\briigikogu\b", "EST"),
          (r"\balthing", "ISL"), (r"dewan rakyat|dewan negara", "MYS"), (r"jatiya sangsad|জাতীয় সংসদ", "BGD"), (r"\btbmm\b", "TUR"),
          (r"\blegco\b|立法會|立法会", "HKG"), (r"立法院", "TWN"), (r"montecitorio|palazzo madama", "ITA"), (r"\bbundesrat\b.*\bwien|nationalrat.*österreich", "AUT"),
          (r"quốc hội", "VNM"), (r"국회", "KOR"), (r"衆議院|参議院|衆院|参院", "JPN"), (r"全国人大", "CHN"), (r"سینیٹ|قومی اسمبلی", "PAK"),
          (r"مجلس شورای اسلامی", "IRN"), (r"\bdpr ri\b|\bsenayan\b", "IDN"), (r"\bcortes generales\b|congreso de los diputados", "ESP"),
          (r"assembleia da república", "PRT"), (r"câmara dos deputados", "BRA")]
BODIES = [(re.compile(p, re.I), iso) for p, iso in BODIES]
ALIASES = {"en": {"U.S.": "USA", "US": "USA", "America": "USA", "UK": "GBR", "Britain": "GBR", "DRC": "COD", "Türkiye": "TUR",
                  "Ivory Coast": "CIV", "UAE": "ARE", "Russia": "RUS", "China": "CHN", "South Korea": "KOR", "North Korea": "PRK",
                  "Czechia": "CZE", "Holland": "NLD", "Burma": "MMR", "Kosovo": "XKX", "Taiwan": "TWN", "Hong Kong": "HKG"},
           "zh": {"中国": "CHN", "中國": "CHN", "美国": "USA", "美國": "USA", "台湾": "TWN", "台灣": "TWN", "香港": "HKG", "英国": "GBR",
                  "英國": "GBR", "日本": "JPN", "韩国": "KOR", "韓國": "KOR", "俄罗斯": "RUS", "俄羅斯": "RUS"},
           "ja": {"米国": "USA", "アメリカ": "USA", "中国": "CHN", "英国": "GBR", "韓国": "KOR", "ロシア": "RUS", "台湾": "TWN"},
           "ko": {"미국": "USA", "중국": "CHN", "영국": "GBR", "일본": "JPN", "러시아": "RUS", "북한": "PRK"},
           "es": {"EE.UU.": "USA", "EEUU": "USA", "Estados Unidos": "USA", "Reino Unido": "GBR"},
           "pt": {"EUA": "USA", "Estados Unidos": "USA", "Reino Unido": "GBR"},
           "fr": {"États-Unis": "USA", "Etats-Unis": "USA", "Royaume-Uni": "GBR", "RDC": "COD"},
           "de": {"USA": "USA", "Großbritannien": "GBR"}, "ru": {"США": "USA", "Россия": "RUS", "Украина": "UKR", "Китай": "CHN"},
           "uk": {"США": "USA", "Росія": "RUS", "Україна": "UKR"}, "ar": {"أمريكا": "USA", "الولايات المتحدة": "USA", "بريطانيا": "GBR"}}
AMBIGUOUS_EN = {"Georgia", "Jordan", "Chad", "Guinea", "Niger", "Dominica", "Turkey", "Jersey", "Mali", "Togo", "Oman", "Cuba", "Peru", "Iran", "Iraq", "Fiji", "Laos"} - {"Cuba", "Peru", "Iran", "Iraq", "Fiji", "Laos", "Mali", "Togo", "Oman", "Niger", "Guinea"}
INFLECTED = {"ru", "uk", "pl", "cs", "hu", "tr", "ro", "el"}
NO_SPACES = {"zh", "ja", "th", "ko"}
SKIP = re.compile(r"\bnhl\b|hockey|ottawa senators|playoff|goalie|football|soccer|cricket|\bnba\b|\bnfl\b|box office|horoscope|"
                  r"recipe|celebrity|fashion|webinar|register now|job opening", re.I)
UA = "legislative-wire/1.0 (news reader for a public map)"
HERE = os.path.dirname(os.path.abspath(__file__))
KEEP_DAYS, PER_LANG, CAP = 120, 350, 6000


def country_patterns():
    """{lang: [(compiled pattern, ISO3)]}, longest names first."""
    try:
        names = json.load(open(os.path.join(HERE, "wire_countries.json"), encoding="utf-8"))
    except Exception:
        names = {}
    out = {}
    for lang in set(list(names) + list(ALIASES)):
        table = dict(names.get(lang, {}))
        table.update(ALIASES.get(lang, {}))
        pats = []
        for name, iso in sorted(table.items(), key=lambda t: -len(t[0])):
            if len(name) < 2 or (lang == "en" and name in AMBIGUOUS_EN):
                continue
            if lang in NO_SPACES or not re.match(r"\w", name):
                rx = re.escape(name)
            elif lang in INFLECTED and len(name) >= 6:
                rx = r"(?<!\w)" + re.escape(name[:-2]) + r"\w{0,4}(?!\w)"
            elif lang in {"de", "nl", "sv"}:
                rx = r"(?<!\w)" + re.escape(name) + r"s?(?!\w)"
            else:
                rx = r"(?<!\w)" + re.escape(name) + r"(?!\w)"
            flags = 0 if (name.isupper() and len(name) <= 4) else re.I
            pats.append((re.compile(rx, flags), iso))
        out[lang] = pats
    return out


def place(title, lang, pats):
    for rx, iso in pats.get(lang, []):
        if rx.search(title):
            return iso
    if lang != "en":
        for rx, iso in pats.get("en", []):
            if rx.search(title):
                return iso
    for rx, iso in BODIES:
        if rx.search(title):
            return iso
    return ""


def clean(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(x or ""))).strip()


def entry_date(e):
    pub = e.get("published_parsed") or e.get("updated_parsed")
    try:
        return int(calendar.timegm(pub) * 1000) if pub else int(time.time() * 1000)
    except Exception:
        return int(time.time() * 1000)


GATES = {}
for _l in LANGS:
    GATES[_l["lang"]] = re.compile((GATES[_l["lang"]].pattern + "|" if _l["lang"] in GATES else "") + _l["gate"], re.I)


def harvest_feeds(pats):
    """The investigative outlets' own feeds. English items pass the old test; others the gate of their language."""
    out = []
    for name, url in FEEDS:
        lang, home = FEED_INFO.get(name, ("en", ""))
        try:
            d = feedparser.parse(url, agent=UA)
            for e in d.entries[:30]:
                title, link = clean(e.get("title", "")), e.get("link", "")
                desc = clean(e.get("summary", "") or e.get("description", ""))
                if not (title and link) or SKIP.search(title):
                    continue
                blob = title + " " + desc[:400]
                if lang == "en":
                    if not (sig(blob) >= 2 and has_leg(blob)):
                        continue
                elif not (lang in GATES and GATES[lang].search(blob)):
                    continue
                iso = place(title, lang, pats)
                it = {"name": name, "title": title, "link": link, "date": entry_date(e), "lang": lang, "iso": iso or home}
                if not iso and home:
                    it["e"] = 1
                out.append(it)
        except Exception as ex:
            print(f"  feed failed: {name}: {ex}")
    return out


def search_job(job):
    L, hl, gl, ceid, cat, q = job
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote_plus(q + " when:7d") +
           "&hl=%s&gl=%s&ceid=%s" % (hl, gl, urllib.parse.quote_plus(ceid)))
    for attempt in range(3):
        try:
            f = feedparser.parse(url, agent=UA)
            if f.entries or attempt == 2:
                return [(L, gl, cat, e) for e in f.entries[:40]]
        except Exception:
            pass
        time.sleep(2 + random.random() * 3)
    return []


def harvest_searches(pats):
    jobs = [(L, hl, gl, ceid, cat, q) for L in LANGS for (hl, gl, ceid) in L["ed"] for (cat, q) in L["q"]]
    with ThreadPoolExecutor(6) as ex:
        got = [x for r in ex.map(search_job, jobs) for x in r]
    out, per = [], {}
    for L, gl, cat, e in got:
        lang = L["lang"]
        title, link = clean(e.get("title", "")), e.get("link", "")
        src = e.get("source") or {}
        src = clean(src.get("title", "")) if hasattr(src, "get") else ""
        if src and title.endswith(" - " + src):
            title = title[:-len(src) - 3]
        if not (title and link) or SKIP.search(title):
            continue
        gate = L["gate"] if not (lang == "en" and gl == "IN") else L["gate"].replace(r"\bcongress|", "")
        if not re.search(gate, title, re.I):
            continue
        iso = place(title, lang, pats)
        it = {"name": src or "Google News", "title": title, "link": link, "date": entry_date(e), "lang": lang, "cat": cat,
              "iso": iso or GL_ISO.get(gl, "")}
        if not iso:
            it["e"] = 1          # placed by the edition it appeared in, not by a country named in the headline
        out.append(it)
        per[lang] = per.get(lang, 0) + 1
    print("  searches kept:", dict(sorted(per.items(), key=lambda t: -t[1])))
    return out


def merge_archive(new, pats):
    path = os.path.join(HERE, "wire_archive.json")
    try:
        arch = json.load(open(path, encoding="utf-8"))
    except Exception:
        arch = []
    for it in arch:                      # items saved before languages were recorded
        if "lang" not in it:
            lang, home = FEED_INFO.get(it.get("name", ""), ("en", ""))
            it["lang"] = "en" if lang != "en" and it["title"].isascii() else lang
            iso = place(it.get("title", ""), it["lang"], pats)
            it["iso"] = iso or home
            if not iso and home:
                it["e"] = 1
            if it["lang"] != "en" and not (it["lang"] in GATES and GATES[it["lang"]].search(it.get("title", ""))):
                it["drop"] = 1
    arch = [x for x in arch if not x.pop("drop", 0)]
    cut = int((time.time() - KEEP_DAYS * 86400) * 1000)
    seen, keys, out, per, added = set(), set(), [], {}, 0
    old_links = {x["link"] for x in arch}
    for it in sorted(new + arch, key=lambda x: -x["date"]):
        key = it.get("lang", "") + re.sub(r"\W+", "", it["title"].lower())[:70]
        if it["link"] in seen or key in keys or it["date"] < cut:
            continue
        n = per.get(it.get("lang", "en"), 0)
        if n >= PER_LANG and it.get("lang") != "en" or n >= PER_LANG * 4:
            continue
        per[it.get("lang", "en")] = n + 1
        seen.add(it["link"]); keys.add(key); out.append(it)
        added += it["link"] not in old_links
    out = out[:CAP]
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"  archive: +{added} new, {len(out)} total, {len(per)} languages")
    return out


def main():
    pats = country_patterns()
    new = harvest_feeds(pats) if "--no-feeds" not in sys.argv else []
    new += harvest_searches(pats) if "--no-search" not in sys.argv else []
    merge_archive(new, pats)
    print("done. wire_archive.json ready.")


if __name__ == "__main__":
    main()
