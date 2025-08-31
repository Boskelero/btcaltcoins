# banners/templatetags/banners.py
from django import template
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import F  # <-- add this import

from banners.services import get_banner
from banners.models import Banner as B

register = template.Library()

@register.simple_tag(takes_context=True)
def render_banner(context, position, sticky=False, dom_id="", hide_hours=4):
    b = get_banner(position)
    if not b:
        return ""

    # impressions
    type(b).objects.filter(pk=b.pk).update(
        impressions=F("impressions") + 1,
        impressions_today=F("impressions_today") + 1,
    )

    html = ""

    if b.creative_type == B.CreativeType.IMAGE:
        link_start = link_end = ""
        if b.link_url:
            click_url = reverse("banners:click", args=[b.id])
            link_start = f'<a href="{click_url}" rel="nofollow sponsored noopener" target="_blank">'
            link_end = "</a>"

        # Use <picture> to swap mobile/desktop
        img_src = b.image_desktop.url if b.image_desktop else (b.image_mobile.url if b.image_mobile else "")
        picture = []
        if b.image_mobile:
            picture.append(f'<source media="(max-width: 576px)" srcset="{b.image_mobile.url}">')
        picture.append(
            f'<img src="{img_src}" alt="{b.image_alt or b.name}" loading="lazy" style="max-width:100%;height:auto;">'
        )

        html = f'{link_start}<picture>{"".join(picture)}</picture>{link_end}'

    elif b.creative_type == B.CreativeType.HTML:
        # Render both variants, rely on bootstrap display utilities
        desk = b.html_desktop or ""
        mob  = b.html_mobile or desk
        html = (
            '<div class="ad-html">'
            f'  <div class="d-none d-sm-block">{desk}</div>'
            f'  <div class="d-block d-sm-none">{mob}</div>'
            '</div>'
        )

    else:  # VIDEO (MP4)
        attrs = []
        if b.video_autoplay: attrs += ["autoplay", "playsinline"]
        if b.video_muted:    attrs += ["muted"]
        if b.video_loop:     attrs += ["loop"]
        if b.video_controls: attrs += ["controls"]
        attrs_str = " ".join(attrs)
        poster = f' poster="{b.video_poster.url}"' if b.video_poster else ""

        # Two responsive <video> tags (desktop + mobile)
        video_desk = ""
        if b.video_desktop:
            video_desk = (
                f'<video class="d-none d-sm-block" {attrs_str}{poster} style="max-width:100%;height:auto;">'
                f'  <source src="{b.video_desktop.url}" type="video/mp4">'
                '</video>'
            )
        video_mob = ""
        if b.video_mobile or b.video_desktop:
            src = b.video_mobile.url if b.video_mobile else b.video_desktop.url
            video_mob = (
                f'<video class="d-block d-sm-none" {attrs_str}{poster} style="max-width:100%;height:auto;">'
                f'  <source src="{src}" type="video/mp4">'
                '</video>'
            )

        core = video_desk + video_mob
        if b.link_url:
            click_url = reverse("banners:click", args=[b.id])
            # overlay link for reliable click-through
            html = (
                '<div style="position:relative;display:inline-block;width:100%;">'
                f'{core}'
                f'<a href="{click_url}" rel="nofollow sponsored noopener" target="_blank" '
                'style="position:absolute;inset:0;display:block;"></a>'
                '</div>'
            )
        else:
            html = core

    if not sticky:
        return mark_safe(html)

    # Sticky wrapper with your dismissal logic (localStorage + cookie fallback)
    element_id = dom_id or f"{position}-banner"
    ls_key = f"{position}Dismissed"
    cookie_name = f"hide_{position}"
    body_class = "has-top-banner" if position == "sticky_top" else ("has-bottom-banner" if position == "sticky_bottom" else "")
    var_name   = "--top-banner-h" if position == "sticky_top" else ("--bottom-banner-h" if position == "sticky_bottom" else "")

    wrapper = f"""
    <div id="{element_id}" class="sticky-banner" style="display:none;">
    <div class="p-2 d-flex justify-content-between align-items-center h-100">
        <div class="flex-grow-1">{html}</div>
        <button id="{element_id}-close" class="close-button-commercial" type="button" aria-label="Close banner">X</button>
    </div>
    </div>

    <script>(function(){{
    var H = {{ h:{int(hide_hours)}, k:"{ls_key}", c:"{cookie_name}" }},
        el = document.getElementById("{element_id}"),
        btn = document.getElementById("{element_id}-close"),
        bodyClass = "{body_class}",
        varName = "{var_name}";

    if(!el || !btn) return;

    function setC(n,v,h){{ var d=new Date(Date.now()+h*3600000); document.cookie=n+"="+v+";expires="+d.toUTCString()+";path=/"; }}
    function getC(n){{ var m=document.cookie.match(new RegExp("(?:^|; )"+n+"=([^;]*)")); return m?m[1]:null; }}

    function save(){{ try{{ localStorage.setItem(H.k, Date.now()); }}catch(e){{ setC(H.c, Date.now(), H.h); }} }}
    function load(){{ try{{ return parseInt(localStorage.getItem(H.k),10); }}catch(e){{ return parseInt(getC(H.c),10); }} }}

    function applyHeight(){{
        if(varName) document.documentElement.style.setProperty(varName, el.offsetHeight + "px");
    }}
    function show(){{
        el.style.display="block";
        applyHeight();
        if(bodyClass) document.body.classList.add(bodyClass);
        window.addEventListener("resize", applyHeight, {{ passive: true }});
    }}
    function hide(){{
        el.style.display="none";
        if(varName) document.documentElement.style.removeProperty(varName);
        if(bodyClass) document.body.classList.remove(bodyClass);
        window.removeEventListener("resize", applyHeight);
    }}

    // Time calculation
    function fmt(ms){{
        var s = Math.floor(ms/1000);
        var h = Math.floor(s/3600); s -= h*3600;
        var m = Math.floor(s/60);   s -= m*60;
        if (h) return h + "h " + m + "m";
        if (m) return m + "m " + s + "s";
        return s + "s";
    }}

    var last = load(), now = Date.now();
    var hidePeriod = H.h * 3600000;
    var left = hidePeriod - (now - (last || 0));

    if (isNaN(last) || left <= 0) {{
        show();
        btn.addEventListener("click", function(){{
        hide();
        save();
        console.log("❌ Banner dismissed – will return in", H.h, "hours");
        }});
    }} else {{
        console.log("⏳ Banner will reappear in ~" + fmt(left));
    }}
    }})();</script>
    """

    return mark_safe(wrapper)


