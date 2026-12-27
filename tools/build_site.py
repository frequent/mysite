import shutil
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]


def get_page_list():
    page_root = ROOT / 'pages'
    return sorted(
        path.relative_to(page_root)
        for path in page_root.rglob('*.html')
    )


def render_partial(partial_path, substitution_dict):
    template = Template(partial_path.read_text(encoding='utf-8'))
    return template.substitute(substitution_dict).rstrip('\n')


def render_page(relative_path):
    page_path = ROOT / 'pages' / relative_path
    template_root = ROOT / 'templates'
    if relative_path.parts[0] in ('en', 'de'):
        template_root = template_root / relative_path.parts[0]
    asset_prefix = '../' * (len(relative_path.parts) - 1)
    substitution_dict = {'asset_prefix': asset_prefix}
    header = render_partial(template_root / 'header.html', substitution_dict)
    footer = render_partial(template_root / 'footer.html', substitution_dict)
    template = Template(page_path.read_text(encoding='utf-8'))
    page_substitution_dict = {
        'header': header,
        'footer': footer,
    }
    return template.substitute(page_substitution_dict)


def main():
    output_root = ROOT / 'dist'
    if output_root.exists():
        shutil.rmtree(output_root)
    shutil.copytree(ROOT / 'static', output_root)
    for relative_path in get_page_list():
        output_path = output_root / relative_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(render_page(relative_path), encoding='utf-8')


if __name__ == '__main__':
    main()
