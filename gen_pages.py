#!/usr/bin/env python3
"""Generate all wiki pages from a template."""
import os

WIKI = "./wiki"

SIDEBAR = """<div class="sidebar">
  <div class="sidebar-header">
    <h1>Codex des<br>Chroniques</h1>
    <div class="ornament">&#9876; &#10087; &#9876;</div>
    <div class="subtitle">Un monde n&eacute; de l&rsquo;ennui des dieux</div>
  </div>
  <nav>
    <div class="nav-section">LE MONDE</div>
    <a href="index.html" class="nav-link{idx}">&#9878; Accueil</a>
    <a href="cosmogonie.html" class="nav-link{cos}">&#9728; Cosmogonie</a>
    <a href="carte.html" class="nav-link{carte}">&#9878; Carte du Monde</a>
    <div class="nav-section">LES ARTS MAGIQUES</div>
    <a href="art-lumineux.html" class="nav-link{lum}">&#9728; Art Lumineux</a>
    <a href="art-sorcellerie.html" class="nav-link{sorc}">&#9889; Sorcellerie</a>
    <a href="art-naturel.html" class="nav-link{nat}">&#9752; Art Naturel</a>
    <a href="art-runique.html" class="nav-link{run}">&#9874; Art Runique</a>
    <a href="art-du-sang.html" class="nav-link{sang}">&#9763; Art du Sang</a>
    <a href="art-astrologie.html" class="nav-link{ast}">&#10022; Astrologie</a>
    <a href="art-tisserrand.html" class="nav-link{tis}">&#9763; Tiseurs de Rangs</a>
    <a href="art-eloquence.html" class="nav-link{elo}">&#9998; Art de l&rsquo;&Eacute;loquence</a>
    <div class="nav-section">CR&Eacute;ATURES & HISTOIRE</div>
    <a href="bestiaire.html" class="nav-link{bes}">&#128027; Bestiaire</a>
    <a href="guerres.html" class="nav-link{gue}">&#9876; Guerres & Conflits</a>
    <a href="chronologie.html" class="nav-link{chr}">&#9201; Chronologie</a>
    <a href="timeline.html" class="nav-link{tl}">&#9201; Timeline interactive</a>
    <div class="nav-section">R&Eacute;CITS & JEU</div>
    <a href="trilogie.html" class="nav-link{tri}">&#128214; La Trilogie</a>
    <a href="rpg.html" class="nav-link{rpg}">&#127922; Jeu de R&ocirc;le</a>
  </nav>
</div>"""

NAV_ITEMS = [
    ("index.html", "Accueil"), ("cosmogonie.html", "Cosmogonie"), ("carte.html", "Carte du Monde"),
    ("art-lumineux.html", "Art Lumineux"), ("art-sorcellerie.html", "Sorcellerie"),
    ("art-naturel.html", "Art Naturel"), ("art-runique.html", "Art Runique"),
    ("art-du-sang.html", "Art du Sang"), ("art-astrologie.html", "Astrologie"),
    ("art-tisserrand.html", "Tiseurs de Rangs"), ("art-eloquence.html", "Art de l&rsquo;&Eacute;loquence"),
    ("bestiaire.html", "Bestiaire"), ("guerres.html", "Guerres"), ("chronologie.html", "Chronologie"),
    ("timeline.html", "Timeline"), ("trilogie.html", "Trilogie"), ("rpg.html", "Jeu de R&ocirc;le"),
]

def make_sidebar(active=None):
    s = SIDEBAR
    keys = {"idx":"", "cos":"", "carte":"", "lum":"", "sorc":"", "nat":"", "run":"", 
            "sang":"", "ast":"", "tis":"", "elo":"", "bes":"", "gue":"", "chr":"", "tl":"", "tri":"", "rpg":""}
    key_map = {"index.html":"idx", "cosmogonie.html":"cos", "carte.html":"carte",
               "art-lumineux.html":"lum", "art-sorcellerie.html":"sorc", "art-naturel.html":"nat",
               "art-runique.html":"run", "art-du-sang.html":"sang", "art-astrologie.html":"ast",
               "art-tisserrand.html":"tis", "art-eloquence.html":"elo", "bestiaire.html":"bes",
               "guerres.html":"gue", "chronologie.html":"chr", "timeline.html":"tl",
               "trilogie.html":"tri", "rpg.html":"rpg"}
    if active and active in key_map:
        keys[key_map[active]] = " active"
    for k, v in keys.items():
        s = s.replace("{" + k + "}", v)
    return s

def page(title, subtitle, content, active=None, prev_link=None, prev_title=None, next_link=None, next_title=None, emblem_svg=None):
    sb = make_sidebar(active)
    emb = ""
    if emblem_svg:
        emb = '<div class="art-header"><svg class="art-emblem" width="80" height="80" viewBox="0 0 80 80"><use href="assets/emblems.svg#%s"/></svg></div>' % emblem_svg
    sub = '<div class="subtitle">%s</div>' % subtitle if subtitle else ""
    nav = '<div class="page-nav">'
    if prev_link:
        nav += '<a href="%s" class="prev"><span class="label">&larr; Pr&eacute;c&eacute;dent</span>%s</a>' % (prev_link, prev_title)
    else:
        nav += "<span></span>"
    if next_link:
        nav += '<a href="%s" class="next"><span class="label">Suivant &rarr;</span>%s</a>' % (next_link, next_title)
    else:
        nav += "<span></span>"
    nav += "</div>"
    return """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%s &mdash; Codex des Chroniques</title>
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<div class="layout">
%s
<div class="main">
<div class="content">
%s
<div class="page-header">
  <h1>%s</h1>
  %s
</div>
%s
%s
</div>
</div>
</div>
</body>
</html>""" % (title, sb, emb, title, sub, content, nav)

def fluff(title, text):
    return '<div class="fluff-box"><div class="fluff-title">%s</div><p>%s</p></div>' % (title, text)

# === Generate all pages ===

# COSMOGONIE
cosmo = """<section>
<h2>Les Dieux</h2>
<p>Les dieux sont des <strong>cr&eacute;atures vivantes mortelles</strong> qui peuplent la galaxie. Leur nature est la <strong>cr&eacute;ation</strong> : ils fa&ccedil;onnent des mondes, des soleils, des galaxies. Pas des divinit&eacute;s abstraites &mdash; des &ecirc;tres vivants, avec un corps, une nature propre, et une mortalit&eacute;. Chaque dieu a une nature qui <strong>rayonne</strong> comme une &eacute;toile rayonne de la lumi&egrave;re.</p>
""" + fluff("COSMOLOGIE POPULAIRE", "Dans les villages de l&rsquo;Empire, les enfants apprennent que les &eacute;toiles sont les fen&ecirc;tres des dieux. Les pr&ecirc;tres ne d&eacute;mentent pas. Les pr&ecirc;tres ne confirment pas non plus. La v&eacute;rit&eacute; est plus simple et plus terrible : les &eacute;toiles ne sont pas des fen&ecirc;tres. Ce sont les dieux eux-m&ecirc;mes. Et la plus sombre d&rsquo;entre elles est &eacute;teinte depuis longtemps.") + """
</section>

<section>
<h2>Le Parricide Fondateur</h2>
<p>Un groupe de dieux, par <strong>ennui et par curiosit&eacute;</strong>, tue l&rsquo;un des leurs. Le meurtre d&rsquo;un dieu n&rsquo;est pas un acte sans pr&eacute;c&eacute;dent &mdash; mais celui-ci est le point de bascule de l&rsquo;histoire.</p>
<p>L&rsquo;ennui et la curiosit&eacute;. Les dieux sont immortels, cr&eacute;ent depuis l&rsquo;&eacute;ternit&eacute;, ont d&eacute;j&agrave; tout fait, tout vu, tout fa&ccedil;onn&eacute;. Le meurtre est le premier acte v&eacute;ritablement <em>in&eacute;dit</em> depuis l&rsquo;&eacute;ternit&eacute; &mdash; le frisson du tabou, le choc de l&rsquo;irr&eacute;versible. <strong>Le meurtre comme premier acte de cr&eacute;ation v&eacute;ritable.</strong></p>
""" + fluff("RUMEUR", "Certains th&eacute;ologiens soutiennent que le dieu sacrifi&eacute; &eacute;tait le plus jeune &mdash; le dernier n&eacute;, celui qui cr&eacute;ait encore avec enthousiasme. Les dieux anciens l&rsquo;ont tu&eacute; par jalousie, disent-ils. D&rsquo;autres disent qu&rsquo;il s&rsquo;est laiss&eacute; tuer. D&rsquo;autres encore disent qu&rsquo;il a pri&eacute; pour qu&rsquo;on le tue. Le d&eacute;bat est h&eacute;r&eacute;tique, naturellement.") + """
</section>

<section>
<h2>La Plan&egrave;te</h2>
<p>Du <strong>corps du dieu mort</strong>, les dieux forgent une <strong>plan&egrave;te</strong>. Le sol est sa chair p&eacute;trifi&eacute;e. Les montagnes sont ses os. Les rivi&egrave;res suivent ses veines. Et les <strong>courants t&eacute;luriques</strong> &mdash; ces flux d&rsquo;&eacute;nergie qui parcourent le monde &mdash; sont son <strong>syst&egrave;me nerveux</strong>, toujours actif, pulsant dans un cadavre qui ne sait pas qu&rsquo;il est mort.</p>
""" + fluff("TEXTES ANCIENS", "&laquo; Le monde n&rsquo;est pas une pierre qui flotte dans le vide. Le monde est un corps. Et ce qui pousse sur un corps, on appelle &ccedil;a une infection &mdash; ou une floraison. Tout d&eacute;pend de qui regarde. &raquo; &mdash; Fragment anonyme, retrouv&eacute; dans les ruines de l&rsquo;&Eacute;loquence") + """
</section>

<section>
<h2>La Transgression</h2>
<p>Avec l&rsquo;<strong>&eacute;nergie divine du dieu sacrifi&eacute;</strong>, les dieux insufflent la <strong>vie, la conscience et l&rsquo;intelligence</strong> aux cr&eacute;atures. Et surtout : ils leur donnent le pouvoir de <strong>cr&eacute;er et manipuler l&rsquo;&eacute;nergie divine</strong> &mdash; un pouvoir <strong>interdit</strong> parmi les dieux eux-m&ecirc;mes. Chaque humain capable de manipuler cette &eacute;nergie est une <strong>violation vivante de la loi divine</strong>.</p>
""" + fluff("TABOU", "L&rsquo;&eacute;nergie divine est interdite aux dieux entre eux. Chaque humain qui la manipule est un criminel par d&eacute;finition. Les dieux ont cr&eacute;&eacute; des criminels par ennui. Et maintenant, ils regardent ce que leurs criminels font. Par curiosit&eacute;.") + """
</section>

<section>
<h2>L&rsquo;&Eacute;nergie Divine</h2>
<p>L&rsquo;&eacute;nergie divine est <strong>omnipr&eacute;sente</strong> mais pas uniform&eacute;ment distribu&eacute;e. Elle se <strong>concentre</strong> dans des <strong>courants t&eacute;luriques</strong> qui parcourent la plan&egrave;te &mdash; les veines et les nerfs du dieu mort. Les <strong>plantes</strong> poussent le long des courants, les <strong>&ecirc;tres vivants</strong> concentrent l&rsquo;&eacute;nergie, les <strong>humains</strong> surtout &mdash; ils sont des <strong>n&oelig;uds de concentration sup&eacute;rieurs</strong>, branch&eacute;s sur le syst&egrave;me nerveux d&rsquo;un cadavre cosmique.</p>
</section>

<section>
<h2>Les 8 Proph&egrave;tes</h2>
<p>Les dieux ont instruit <strong>8 humains originels</strong> &mdash; juste la <strong>technique</strong>, pas la cosmogonie. Chacun a transmis &agrave; sa tribu sa mani&egrave;re d&rsquo;utiliser l&rsquo;&eacute;nergie. Les <strong>8 tribus originelles</strong> &eacute;taient s&eacute;par&eacute;es g&eacute;ographiquement. L&rsquo;&eacute;nergie est une, les arts sont multiples.</p>
<h3>Les 5 Collaborateurs</h3>
<p>Lumineux, Sorcier, Runique, Astrologue et &Eacute;loquence se sont associ&eacute;s. Leur vision commune : accepter leur condition, vivre normalement. Mais leurs cultures ont rapidement devenues rivales.</p>
<h3>Les 3 Solitaires</h3>
<p><strong>Tserand</strong> (Tiseurs de Rangs) &mdash; a cach&eacute; son jeu. Faisait semblant de collaborer. Son projet de r&eacute;volte &eacute;tait d&eacute;j&agrave; form&eacute;.</p>
<p><strong>Le Sanguinaire</strong> (Art du Sang) &mdash; la puissance brute l&rsquo;a rendu <em>fou</em>. Parti faire l&rsquo;exp&eacute;rience pure : sensation, douleur, plaisir, violence.</p>
<p><strong>Le R&ecirc;veur</strong> (Art Naturel) &mdash; fascin&eacute; par la nature. Parti par <em>&eacute;merveillement</em>. A choisi de se fondre dans les for&ecirc;ts.</p>
""" + fluff("LE MYST&Egrave;RE ORIGINEL", "Les humains ne savent pas pourquoi ils peuvent faire &ccedil;a. Ils ne savent pas que les dieux ont tu&eacute; l&rsquo;un des leurs. Ils ne savent pas que la plan&egrave;te est un corps. Ils savent juste faire.") + """
</section>"""

with open(os.path.join(WIKI, "cosmogonie.html"), "w") as f:
    f.write(page("Cosmogonie", "Les dieux, le meurtre, et la naissance d&rsquo;un monde", cosmo, "cosmogonie", next_link="carte.html", next_title="Carte du Monde"))

# CARTE
carte = """<div class="map-container">
<img src="world_map.png" alt="Carte du Monde" style="max-width:100%; border: 2px solid var(--border-gold);">
</div>
<p>Le monde est un continent unique, entour&eacute; d&rsquo;oc&eacute;an. Sa forme est irr&eacute;guli&egrave;re &mdash; les c&ocirc;tes sont dentel&eacute;es, les montagnes forment des cha&icirc;nes qui suivent les anciennes fractures du dieu mort, et les rivi&egrave;res serpentent le long des veines t&eacute;luriques.</p>
""" + fluff("G&Eacute;OGRAPHIE SACR&Eacute;E", "Pour les peuples de l&rsquo;Art Naturel, chaque montagne est une c&ocirc;te bris&eacute;e du dieu mort. Chaque rivi&egrave;re suit une veine. Chaque volcan est un point n&eacute;vralgique &mdash; un n&oelig;ud du syst&egrave;me nerveux o&ugrave; l&rsquo;&eacute;nergie divine pulse encore, trop forte pour que la chair la contienne.") + """
<h2>Les Peuples du Continent</h2>
<table>
<tr><th>Peuple</th><th>Localisation</th><th>Territoire</th></tr>
<tr><td><strong>Empire Lumineux</strong></td><td>Centre-est</td><td>Plateau montagneux, capitale Aethelar</td></tr>
<tr><td><strong>Sorcellerie</strong></td><td>Ouest</td><td>Montagnes escarp&eacute;es, La Citadelle</td></tr>
<tr><td><strong>Art Naturel</strong></td><td>Nord-est</td><td>For&ecirc;ts anciennes, volcans</td></tr>
<tr><td><strong>Art Runique</strong></td><td>Nord</td><td>Montagnes, mines de fer, clans</td></tr>
<tr><td><strong>Art du Sang</strong></td><td>Sud-est</td><td>Steppes arides, nomades</td></tr>
<tr><td><strong>Astrologie</strong></td><td>Sud-ouest</td><td>D&eacute;sert, bord de mer, cit&eacute;s-&Eacute;tats</td></tr>
<tr><td><strong>Tisserrands</strong></td><td>Centre</td><td>Dispers&eacute;s, cach&eacute;s partout</td></tr>
<tr><td><strong>&Eacute;loquence</strong></td><td>Centre-ouest</td><td>Plaines &mdash; disparu, ruines</td></tr>
</table>
<h2>Routes et Commerce</h2>
<p>Les routes commerciales rayonnent depuis Aethelar. Les routes maritimes longent les c&ocirc;tes. Les caravanes traversent le d&eacute;sert port&eacute;es par des l&eacute;zards g&eacute;ants, et les sorciers voyagent seuls sur les routes de l&rsquo;int&eacute;rieur.</p>
""" + fluff("CARTE ANCIENNE", "Cette carte est retravaill&eacute;e &agrave; partir des observations des astrologues, qui cartographient tout. Les Naturels n&rsquo;utilisent pas de cartes &mdash; la for&ecirc;t conna&icirc;t son chemin. Les Tisserrands ne figurent sur aucune carte. Ce n&rsquo;est pas un oubli.")

with open(os.path.join(WIKI, "carte.html"), "w") as f:
    f.write(page("Carte du Monde", "Le continent et ses peuples", carte, "carte", prev_link="cosmogonie.html", prev_title="Cosmogonie", next_link="art-lumineux.html", next_title="Art Lumineux"))

# SORCELLERIE
sorc = """<section>
<h2>Arch&eacute;type Culturel</h2>
<p>Flamboyants, ostentatoires &mdash; un peu californiens. Mercenaires, bodybuilders, collectionneurs. Le sorcier riche est celui qui a le plus gros corps, le plus d&rsquo;artefacts, le plus de pouvoirs &mdash; et il le <strong>montre</strong>.</p>
</section>
<section>
<h2>Le Principe</h2>
<p>Le sorcier puise <strong>directement dans sa propre force vitale</strong> pour manifester ce qu&rsquo;il imagine. Pas de puits collectif, pas de conclave &mdash; <strong>lui seul paie le prix</strong>. Le co&ucirc;t : de la fatigue &agrave; l&rsquo;&eacute;vanouissement jusqu&rsquo;&agrave; la <strong>mort</strong>. Un sorcier qui tente trop meurt &agrave; la t&acirc;che.</p>
</section>
<section>
<h2>Le Physique</h2>
<p>Les sorciers sont <strong>athl&eacute;tiques, muscl&eacute;s, sains</strong> &mdash; parce que plus ton corps est d&eacute;velopp&eacute;, plus tu as d&rsquo;&eacute;nergie vitale. La magie se nourrit de <strong>muscle, de souffle, de vitalit&eacute; animale</strong>. Un sorcier puissant est forc&eacute;ment en pleine forme &mdash; c&rsquo;est m&eacute;canique, pas esth&eacute;tique.</p>
</section>
<section>
<h2>Les Sorts &mdash; Parchemins et Science</h2>
<p>Un sort est un <strong>parchemin</strong> d&eacute;crivant une proc&eacute;dure optimis&eacute;e. Le parchemin facilite l&rsquo;effort d&rsquo;imagination : au lieu d&rsquo;imaginer from scratch (co&ucirc;teux), le sorcier suit le protocole, d&eacute;j&agrave; <strong>calibr&eacute; pour minimiser le co&ucirc;t</strong>. Les sorts sont la <strong>monnaie</strong> la plus pr&eacute;cieuse. Les sorciers sont des <strong>chercheurs</strong> &mdash; ils exp&eacute;rimentent, optimisent, trouvent des raccourcis.</p>
</section>
<section>
<h2>La Citadelle</h2>
<p>Immense tour qui monte, qui monte. Hub des sorciers &mdash; pas une &eacute;cole, pas une &Eacute;glise. Un <strong>bazar d&rsquo;artefacts</strong>, un lieu d&rsquo;&eacute;change entre pairs. Pas de hi&eacute;rarchie, pas de clerg&eacute; &mdash; des pairs qui se rencontrent, n&eacute;gocient, comparent. La Citadelle est surtout une <strong>biblioth&egrave;que</strong> &mdash; o&ugrave; les parchemins sont conserv&eacute;s, &eacute;chang&eacute;s, copi&eacute;s, vendus.</p>
</section>
<section>
<h2>La Hi&eacute;rarchie &mdash; Le Conseil des 11</h2>
<p>La plupart des sorciers sont non class&eacute;s. Au-dessus : grades num&eacute;rot&eacute;s. Le sommet : les <strong>10 plus puissants</strong> + le num&eacute;ro 1 = le <strong>Conseil des 11</strong>. L&rsquo;oligarchie qui gouverne la Citadelle. Chaque membre peut &ecirc;tre d&eacute;fait et remplac&eacute;.</p>
<p><strong>L&rsquo;ascension &mdash; le duel</strong> : la seule mani&egrave;re de monter en grade est un <strong>duel officiel</strong> devant t&eacute;moins. Pas de nomination, pas de faveur &mdash; on se bat, on gagne ou on perd.</p>
</section>
<section>
<h2>Les Sous-Arts</h2>
<h3>Les Aventuriers (Mercenaires)</h3>
<p>Parcourent le monde, collectionnent d&rsquo;artefacts, flamboyants. Arch&eacute;type : le <strong>mage classique</strong> &mdash; mais en version bodybuild&eacute;e.</p>
<h3>Les Artefactiers (S&eacute;dentaires)</h3>
<p>Restent &agrave; la Citadelle, fabriquent objets, composants, parchemins. Les <strong>ing&eacute;nieurs</strong> de la sorcellerie.</p>
<h3>Les M&eacute;ditatifs du Corps</h3>
<p>Fous de musculation, asc&egrave;tes du corps, repoussent les limites de leur r&eacute;servoir d&rsquo;&eacute;nergie vitale.</p>
</section>
<section>
<h2>Corben &mdash; Le Sorcier Itin&eacute;rant</h2>
<p>Corben est un sorcier itin&eacute;rant l&eacute;gendaire qui a travers&eacute; tous les peuples du continent et &eacute;crit <strong>Les Voyages de Corben</strong> &mdash; un journal de voyage mondialement connu &agrave; l&rsquo;&eacute;poque de la trilogie. Corben a vu les Tisserrands avant tout le monde, les a d&eacute;crits, mais les aventuriers n&rsquo;ont <strong>pas de voix politique</strong>. Les institutions n&rsquo;&eacute;coutent pas les voyageurs. Les institutions &eacute;coutent leurs conseillers &mdash; qui sont pr&eacute;cis&eacute;ment les Tisserrands infiltr&eacute;s.</p>
""" + fluff("LE JOURNAL DE CORBEN", "&laquo; J&rsquo;ai vu le mal. Je l&rsquo;ai d&eacute;crit. Personne ne m&rsquo;a cru. Les rois &eacute;coutent leurs conseillers, et leurs conseillers sont le mal. Les aventuriers le savent. Mais les aventuriers ne sont pas des rois. &raquo; &mdash; Corben, derni&egrave;re page de son journal") + """
</section>
<section>
<h2>Sorts RPG &mdash; Sorcellerie</h2>
<table>
<tr><th>Sort</th><th>Effet</th><th>Co&ucirc;t (RE)</th></tr>
<tr><td><strong>Boule de feu</strong></td><td>1d6 d&eacute;g&acirc;ts + 1d6/niveau</td><td>1 RE par d6</td></tr>
<tr><td><strong>Bouclier d&rsquo;&eacute;nergie</strong></td><td>Absorbe 2d6 d&eacute;g&acirc;ts</td><td>2 RE</td></tr>
<tr><td><strong>Manifestation d&rsquo;objet</strong></td><td>Cr&eacute;e un objet simple</td><td>1-3 RE</td></tr>
<tr><td><strong>Foudre</strong></td><td>3d6 d&eacute;g&acirc;ts</td><td>5 RE</td></tr>
<tr><td><strong>Drain d&rsquo;artefact</strong></td><td>Puise l&rsquo;&eacute;nergie d&rsquo;un artefact</td><td>Restaure RE</td></tr>
<tr><td><strong>Superposition</strong></td><td>+2 Force pendant 1 tour</td><td>3 RE</td></tr>
<tr><td><strong>T&eacute;l&eacute;portation courte</strong></td><td>10m</td><td>4 RE</td></tr>
</table>
</section>"""

with open(os.path.join(WIKI, "art-sorcellerie.html"), "w") as f:
    f.write(page("La Sorcellerie", "L&rsquo;Art des Sorciers &mdash; mercenaires flamboyants, duels, Citadelle", sorc, "sorc", prev_link="art-lumineux.html", prev_title="Art Lumineux", next_link="art-naturel.html", next_title="Art Naturel"))

print("Generated: cosmogonie.html, carte.html, art-sorcellerie.html")
print("Remaining: naturel, runique, sang, astrologie, tisserrand, eloquence, bestiaire, guerres, chronologie, trilogie, rpg, index")
