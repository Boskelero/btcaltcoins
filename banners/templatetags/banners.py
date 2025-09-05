from django import template
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.db.models import F
from banners.services import get_banner
from banners.models import Banner as B

register = template.Library()

@register.simple_tag(takes_context=True)
def render_banner(
    context,
    position,
    sticky=False,
    dom_id="",
    hide_hours=1,
    height=None,
    mobile_height=None,
):
    """
    height: desktop fallback height in px (e.g. 85)
    mobile_height: mobile fallback height in px (e.g. 50)

    We still measure the real height once media loads, so these are just
    safe defaults to avoid any initial flash/gap.
    """
    b = get_banner(position)
    if not b:
        return ""

    # bump impressions
    type(b).objects.filter(pk=b.pk).update(
        impressions=F("impressions") + 1,
        impressions_today=F("impressions_today") + 1,
    )

    # ----- Build media (image/html/video) -----
    # We always place the creative inside a "banner-click-wrap" (position:relative),
    # and if link_url is present we add a full-cover absolute <a> overlay.
    overlay_start = overlay_end = ""
    if b.link_url:
        click_url = reverse("banners:click", args=[b.id])
        overlay_start = (
            f'<a class="banner-click-overlay" href="{click_url}" '
            f'rel="nofollow sponsored noopener" target="_blank" aria-label="{b.name}"></a>'
        )

    media_html = ""

    if b.creative_type == B.CreativeType.IMAGE:
        src = (
            b.image_desktop.url
            if b.image_desktop
            else (b.image_mobile.url if b.image_mobile else "")
        )
        bits = []
        if b.image_mobile:
            bits.append(
                f'<source media="(max-width: 576px)" srcset="{b.image_mobile.url}">'
            )
        bits.append(
            # fluid like Bootstrap: width:100%; height:auto; JS measures height
            f'<img src="{src}" alt="{b.image_alt or b.name}" class="banner-fluid-el" loading="lazy">'
        )
        media_html = f'<picture class="banner-fluid-holder">{"".join(bits)}</picture>'

    elif b.creative_type == B.CreativeType.HTML:
        desk = b.html_desktop or ""
        mob  = b.html_mobile or desk
        media_html = (
            '<div class="banner-fluid-holder">'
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

        video_desk = ""
        if b.video_desktop:
            video_desk = (
                f'<video class="d-none d-sm-block banner-fluid-el" {attrs_str}{poster}>'
                f'  <source src="{b.video_desktop.url}" type="video/mp4">'
                '</video>'
            )
        video_mob = ""
        if b.video_mobile or b.video_desktop:
            src = b.video_mobile.url if b.video_mobile else b.video_desktop.url
            video_mob = (
                f'<video class="d-block d-sm-none banner-fluid-el" {attrs_str}{poster}>'
                f'  <source src="{src}" type="video/mp4">'
                '</video>'
            )
        media_html = f'<div class="banner-fluid-holder">{video_desk}{video_mob}</div>'

    # Wrap creative in a relative container and inject clickable overlay if any
    html = f'<div class="banner-click-wrap">{media_html}{overlay_start}</div>'

    if not sticky:
        return mark_safe(html)

    # ---------- sticky wrapper + measurement ----------
    element_id = dom_id or f"{position}-banner"
    shell_class = "sticky-top-shell" if position == "sticky_top" else "sticky-bottom-shell"
    body_class = "has-top-banner" if position == "sticky_top" else "has-bottom-banner"
    var_name = "--top-banner-h" if position == "sticky_top" else "--bottom-banner-h"
    var_name_m = "--top-banner-h-mobile" if position == "sticky_top" else "--bottom-banner-h-mobile"

    # per-banner fallback heights (CSS vars)
    inline_vars = []
    if height is not None:
        inline_vars.append(f"{var_name}:{int(height)}px")
    if mobile_height is not None:
        inline_vars.append(f"{var_name_m}:{int(mobile_height)}px")
    style_attr = (
        f' style="display:none;{";".join(inline_vars)}"'
        if inline_vars
        else ' style="display:none;"'
    )

    wrapper = f"""
        <div id="{element_id}" class="sticky-banner {shell_class}"{style_attr}>
        <div class="p-0 d-flex justify-content-between align-items-center h-100">
            <div class="flex-grow-1 h-100">{html}</div>
            <button id="{element_id}-close" class="close-button-commercial" type="button" aria-label="Close banner">X</button>
        </div>
        </div>

        <script>(function(){{
        var H={{h:{int(hide_hours)}, k:"{position}Dismissed", c:"hide_{position}"}},
            el=document.getElementById("{element_id}"),
            btn=document.getElementById("{element_id}-close"),
            varName="{var_name}",
            varNameM="{var_name_m}",
            CAP=82; // <= hard cap in px

        if(!el||!btn) return;

        function setC(n,v,h){{var d=new Date(Date.now()+h*3600000);document.cookie=n+"="+v+";expires="+d.toUTCString()+";path=/";}}
        function getC(n){{var m=document.cookie.match(new RegExp("(?:^|; )"+n+"=([^;]*)"));return m?m[1]:null;}}
        function save(){{try{{localStorage.setItem(H.k, Date.now());}}catch(e){{setC(H.c, Date.now(), H.h);}}}}
        function load(){{try{{return parseInt(localStorage.getItem(H.k),10);}}catch(e){{return parseInt(getC(H.c),10);}}}}

        function measure(){{
            var inner = el.querySelector('.banner-fluid-holder');
            var h = inner ? Math.round(inner.getBoundingClientRect().height) : Math.round(el.offsetHeight);

            // ⛔ clamp to 82px max
            h = Math.min(h, CAP);

            // lock shell & sync CSS vars used for padding/navbar offset
            el.style.height = h + "px";
            document.documentElement.style.setProperty(varName, h + "px");
            if (window.matchMedia("(max-width: 576px)").matches) {{
            document.documentElement.style.setProperty(varNameM, h + "px");
            }}
        }}

        var raf;
        function onResize(){{ cancelAnimationFrame(raf); raf = requestAnimationFrame(measure); }}

        function bindLoads(){{
            var media = el.querySelectorAll(".banner-fluid-el");
            media.forEach(function(m){{
            if (m.tagName === "IMG") {{
                m.addEventListener("load", measure);
            }} else {{
                m.addEventListener("loadeddata", measure);
                m.addEventListener("loadedmetadata", measure);
            }}
            }});
        }}

        function show(){{
            el.style.display="block";
            document.body.classList.add("{body_class}");
            bindLoads();
            measure();
            window.addEventListener("resize", onResize, {{passive:true}});
        }}

        function hide(){{
            el.style.display="none";
            document.body.classList.remove("{body_class}");
            window.removeEventListener("resize", onResize);
        }}

        var last=load(), now=Date.now(), left=H.h*3600000-(now-(last||0));
        if(isNaN(last)||left<=0){{ show(); btn.addEventListener("click", function(){{ hide(); save(); }}); }}
        }})();</script>
        """
    return mark_safe(wrapper)

