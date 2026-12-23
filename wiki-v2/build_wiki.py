#!/usr/bin/env python3
"""
Convertit le codex markdown en wiki HTML statique — style Warhammer RPG 1ère édition.
"""
import markdown
import re
import os
from html import escape

CODEX_PATH = "./00-foundations.md"
OUTPUT_PATH = "./wiki/index.html"

# Emblèmes SVG pour chaque art
ART_EMBLEMS = {
    'art-lumineux': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#c5a050" stroke-width="1.5" stroke-linecap="round" opacity="0.8"><path d="M50 15 L50 35 M65 20 L58 38 M80 35 L65 45 M85 50 L65 50 M80 65 L65 55 M65 80 L58 62 M50 85 L50 65 M35 80 L42 62 M20 65 L35 55 M15 50 L35 50 M20 35 L35 45 M35 20 L42 38"/><circle cx="50" cy="50" r="12" fill="#c5a050" opacity="0.15"/><circle cx="50" cy="50" r="6" fill="#c5a050" opacity="0.3"/></g></svg>''',
    'art-sorcellerie': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#9B30FF" stroke-width="1.5" stroke-linecap="round" opacity="0.7"><path d="M45 80 L45 30 L55 30 L55 80 M40 80 L60 80 L60 75 L40 75 Z"/><rect x="48" y="40" width="4" height="6" fill="#9B30FF" opacity="0.4"/><rect x="48" y="52" width="4" height="6" fill="#9B30FF" opacity="0.4"/><rect x="48" y="64" width="4" height="6" fill="#9B30FF" opacity="0.4"/><path d="M55 25 L48 18 L53 15 L45 8" stroke-width="2"/></g></svg>''',
    'art-naturel': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#228B22" stroke-width="1.5" stroke-linecap="round" opacity="0.7"><path d="M50 85 L50 55"/><path d="M50 55 L35 45 M50 60 L38 50 M50 50 L40 38 M50 45 L45 35"/><path d="M50 55 L65 45 M50 60 L62 50 M50 50 L60 38 M50 45 L55 35"/><circle cx="45" cy="35" r="8" fill="#228B22" opacity="0.15"/><circle cx="55" cy="30" r="10" fill="#228B22" opacity="0.12"/><circle cx="50" cy="25" r="7" fill="#228B22" opacity="0.1"/><path d="M50 85 L45 92 M50 85 L55 92 M50 85 L50 95"/></g></svg>''',
    'art-runique': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#CD853F" stroke-width="1.5" stroke-linecap="round" opacity="0.7"><path d="M35 35 L65 35 L65 45 L35 45 Z"/><path d="M48 45 L48 80 M52 45 L52 80"/><path d="M30 30 L25 25 M70 30 L75 25 M30 48 L25 50 M70 48 L75 50"/><path d="M42 38 L42 42 M50 37 L50 43 M58 38 L58 42" stroke-width="1.2"/></g></svg>''',
    'art-sang': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#DC143C" stroke-width="1.5" stroke-linecap="round" opacity="0.7"><path d="M50 20 Q48 25 50 35 Q52 25 50 20 Z" fill="#DC143C" opacity="0.2"/><path d="M35 40 Q33 45 35 52 Q37 45 35 40 Z" fill="#DC143C" opacity="0.15"/><path d="M65 40 Q63 45 65 52 Q67 45 65 40 Z" fill="#DC143C" opacity="0.15"/><path d="M30 70 Q50 85 70 70" stroke-width="2"/><path d="M25 65 L35 72 M75 65 L65 72"/></g></svg>''',
    'art-astrologie': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#00CED1" stroke-width="1.5" stroke-linecap="round" opacity="0.7"><path d="M50 15 L53 25 L63 25 L55 31 L58 41 L50 35 L42 41 L45 31 L37 25 L47 25 Z" fill="#00CED1" opacity="0.1"/><path d="M50 50 L40 70 L50 85 L60 70 Z" fill="#00CED1" opacity="0.1"/><path d="M50 50 L50 85 M40 70 L60 70"/><path d="M20 30 L30 25 M70 25 L80 30 M20 75 L30 80 M70 80 L80 75"/></g></svg>''',
    'art-tisserrand': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#8B2020" stroke-width="1.5" stroke-linecap="round" opacity="0.6"><circle cx="50" cy="50" r="6" fill="#8B2020" opacity="0.3"/><path d="M50 44 L50 20 M50 56 L50 80 M44 50 L20 50 M56 50 L80 50"/><path d="M46 46 L30 30 M54 46 L70 30 M46 54 L30 70 M54 54 L70 70"/></g></svg>''',
    'art-eloquence': '''<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="art-emblem"><g fill="none" stroke="#4169E1" stroke-width="1.5" stroke-linecap="round" opacity="0.5"><path d="M35 20 Q50 30 65 20 Q55 50 45 80" stroke-width="2"/><path d="M40 25 L60 25" stroke-width="1"/><path d="M25 50 Q30 45 35 50" opacity="0.5"/><path d="M65 50 Q70 45 75 50" opacity="0.5"/><path d="M20 60 Q30 50 40 60" opacity="0.3"/><path d="M60 60 Q70 50 80 60" opacity="0.3"/></g></svg>''',
}

# Mapping titre d'art -> clé d'emblème
ART_TITLE_MAP = {
    'Art I — L\'Art Lumineux': 'art-lumineux',
    'Art II — La Sorcellerie': 'art-sorcellerie',
    'Art III — L\'Art Naturel': 'art-naturel',
    'Art IV — L\'Art Runique': 'art-runique',
    'Art V — L\'Art du Sang': 'art-sang',
    'Art VI — L\'Art de l\'Astrologie': 'art-astrologie',
    'Art VII — L\'Art des Tisseurs de Rangs': 'art-tisserrand',
    'Art VIII — L\'Art de l\'Éloquence': 'art-eloquence',
}

# Extension markdown
md = markdown.Markdown(extensions=[
    'tables', 'fenced_code', 'toc', 'sane_lists', 'nl2br'
], extension_configs={
    'toc': {'permalink': '»'}
})

def read_codex():
    with open(CODEX_PATH, 'r', encoding='utf-8') as f:
        return f.read()

def slugify(text):
    slug = re.sub(r'[^\w\s-]', '', text.lower().strip())
    slug = re.sub(r'[\s]+', '-', slug)
    return slug

def build_nav_structure(lines):
    nav = []
    current_section = None
    current_art = None
    
    for line in lines:
        line = line.strip()
        if line.startswith('# ') and not line.startswith('## '):
            title = line[2:].strip()
            nav.append({'level': 1, 'title': title, 'id': slugify(title), 'children': []})
            current_section = nav[-1]
            current_art = None
        elif line.startswith('## ') and not line.startswith('### '):
            title = line[3:].strip()
            entry = {'level': 2, 'title': title, 'id': slugify(title), 'children': []}
            if current_section:
                current_section['children'].append(entry)
                current_art = entry
        elif line.startswith('### ') and not line.startswith('#### '):
            title = line[4:].strip()
            entry = {'level': 3, 'title': title, 'id': slugify(title), 'children': []}
            if current_art:
                current_art['children'].append(entry)
    
    return nav

def render_nav(nav):
    html = '<div id="sidebar-header">\n'
    html += '<h1>Codex</h1>\n'
    html += '<div class="subtitle">Des Chroniques</div>\n'
    html += '</div>\n'
    html += '<nav id="sidebar-nav">\n<ul>\n'
    
    for section in nav:
        html += f'<li><a href="#{section["id"]}">{escape(section["title"])}</a>'
        if section['children']:
            html += '\n<ul class="nav-sub">\n'
            for child in section['children']:
                cls = ''
                if 'Art' in child['title'] or 'Sorcellerie' in child['title'] or 'Tiseurs' in child['title']:
                    cls = ' class="art-link"'
                html += f'<li{cls}><a href="#{child["id"]}">{escape(child["title"])}</a>'
                if child['children']:
                    html += '\n<ul class="nav-subsub">\n'
                    for subchild in child['children']:
                        html += f'<li><a href="#{subchild["id"]}">{escape(subchild["title"])}</a></li>\n'
                    html += '</ul>\n'
                html += '</li>\n'
            html += '</ul>\n'
        html += '</li>\n'
    
    html += '</ul>\n</nav>\n'
    html += '<div id="sidebar-footer">⚔ Document vivant ⚔</div>\n'
    return html

def inject_emblems(html_content):
    """Injecte les emblèmes SVG dans les en-têtes d'arts."""
    for title, emblem_key in ART_TITLE_MAP.items():
        # Le markdown génère des <h2> avec des IDs basés sur le slug
        # On cherche le pattern <h2 id="...">Art X — ...
        pattern = r'(<h2[^>]*>)(Art [IV]+[^<]*)'
        if title.split(' — ')[0].split(' —')[0] in html_content:
            # Plus simple : on cherche les h2 qui contiennent "Art I", "Art II", etc.
            art_num = title.split(' — ')[0]  # "Art I", "Art II", etc.
            if art_num in html_content:
                emblem = ART_EMBLEMS.get(emblem_key, '')
                html_content = html_content.replace(
                    f'>{art_num} —',
                    f'>{emblem}<span style="vertical-align:middle;">{art_num} —',
                    1
                )
    return html_content

def add_section_dividers(html_content):
    """Ajoute des diviseurs ornementaux entre les sections principales."""
    # Remplacer les <hr/> par des diviseurs stylisés
    divider = '<div class="section-divider"><span class="symbol">⚔ ❦ ⚔</span></div>'
    html_content = html_content.replace('<hr/>', divider)
    html_content = html_content.replace('<hr />', divider)
    return html_content

def build_html(content_html, nav_html):
    ornament_svg = '<div class="ornament">⚔ ❦ ⚔</div>'
    
    html = f'''<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Codex des Chroniques — Un monde né de l'ennui des dieux</title>
    <link rel="stylesheet" href="style.css">
    <link rel="stylesheet" href="illustrations.css">
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='75' font-size='80'>⚔</text></svg>">
</head>
<body>
    <aside id="sidebar">
        {nav_html}
    </aside>
    <div id="content-wrapper">
        <main id="content">
            <div style="text-align:center; padding:30px 0 15px; margin-bottom:20px; border-bottom:1px solid var(--border-dark);">
                <div style="font-size:32px; color:var(--accent-gold); margin-bottom:8px; text-shadow:0 0 20px rgba(197,160,80,0.3);">⚔</div>
                <h1 style="border:none; margin:0; padding:0; font-size:28px;">Codex des Chroniques</h1>
                <p style="font-family:'IM Fell English',serif; font-style:italic; color:var(--text-muted); font-size:15px; margin-top:10px;">
                    Un monde né de l'ennui des dieux
                </p>
                {ornament_svg}
            </div>
            {content_html}
            <div class="ornament">⚔ ❦ ⚔</div>
            <div style="text-align:center; color:var(--text-muted); font-size:12px; padding:20px 0 40px;">
                <p>Document vivant — enrichi au fil des sessions</p>
            </div>
        </main>
    </div>
    <script>
        (function() {{
            var headings = document.querySelectorAll('h1, h2, h3');
            var navLinks = document.querySelectorAll('#sidebar-nav a');
            var content = document.getElementById('content-wrapper');
            
            function updateActive() {{
                var scrollPos = content.scrollTop;
                var activeId = null;
                headings.forEach(function(h) {{
                    if (h.offsetTop - 100 <= scrollPos) {{
                        activeId = h.id;
                    }}
                }});
                navLinks.forEach(function(link) {{
                    link.classList.remove('active');
                    if (link.getAttribute('href') === '#' + activeId) {{
                        link.classList.add('active');
                    }}
                }});
            }}
            
            content.addEventListener('scroll', updateActive);
            
            navLinks.forEach(function(link) {{
                link.addEventListener('click', function(e) {{
                    e.preventDefault();
                    var target = document.querySelector(this.getAttribute('href'));
                    if (target) {{
                        content.scrollTo({{ top: target.offsetTop - 20, behavior: 'smooth' }});
                    }}
                }});
            }});
        }})();
    </script>
</body>
</html>'''
    return html

def main():
    codex = read_codex()
    lines = codex.split('\n')
    
    md.reset()
    content_html = md.convert(codex)
    
    # Post-processing
    content_html = add_section_dividers(content_html)
    content_html = inject_emblems(content_html)
    
    nav = build_nav_structure(lines)
    nav_html = render_nav(nav)
    
    final_html = build_html(content_html, nav_html)
    
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
        f.write(final_html)
    
    print(f"Wiki généré: {OUTPUT_PATH}")
    print(f"Taille: {os.path.getsize(OUTPUT_PATH)} bytes ({os.path.getsize(OUTPUT_PATH)/1024:.1f} KB)")

if __name__ == '__main__':
    main()
