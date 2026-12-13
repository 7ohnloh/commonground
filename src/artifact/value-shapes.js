// Value shapes tab: every building's spider chart on one page.
// Self-contained: it adds its own nav link, its own section (#fpView, after #awardsView) and handles #value-shapes.
// It reads the same building data as the map (cg.json) and photos.json, so numbers stay in step with the rest of the site.
import cgData from './data/cg.json'
import photosData from './data/photos.json'
(() => {
const CSS = `
#fpView{--fp-ora:#f05628;--fp-edge:#b5aea1;--fp-line:#e4dfd5;--fp-pub:#d45a7a;--fp-pubf:rgba(212,90,122,.2);--fp-exp:#e0a714;--fp-expf:rgba(245,198,79,.32);padding-top:28px;padding-bottom:80px}
#fpView .fp-head h1{margin:14px 0 0;font-family:'Inter Tight',system-ui,sans-serif;font-weight:300;font-size:clamp(36px,3.6vw,100px);line-height:1.05;letter-spacing:-.04em}
#fpView .fp-head p{margin:14px 0 0;max-width:680px;font-size:16px;line-height:1.5;color:var(--body)}
#fpView .fp-head p b{color:var(--ink);font-weight:600}
#fpView .fp-how{margin-top:28px;padding-top:20px;border-top:1px solid var(--rule)}
#fpView .fp-how h2{margin:0;font-family:'Inter Tight',system-ui,sans-serif;font-weight:600;font-size:20px;letter-spacing:-.02em;color:var(--fp-ora)}
#fpView .fp-how-cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px 32px;margin-top:10px}
#fpView .fp-how-cols p{margin:0;font-size:15px;line-height:1.5;color:var(--body)}
#fpView .fp-how-cols b{color:var(--ink);font-weight:600}
#fpView .fp-how .fp-note{margin-top:14px;padding-top:0;border-top:0}
@media (max-width:760px){#fpView .fp-how-cols{grid-template-columns:1fr}}
#fpView .fp-legend{display:flex;gap:16px;font-size:13px;color:var(--body);margin-top:2px}
#fpView .fp-legend[hidden]{display:none}
#fpView .fp-legend span{display:inline-flex;align-items:center;gap:7px}
#fpView .fp-legend i{width:14px;height:10px;border:2px solid var(--c);background:var(--cf)}
#fpView .fp-search{position:relative;display:flex;align-items:center}
#fpView .fp-search svg{position:absolute;left:12px;color:var(--muted);pointer-events:none}
#fpView .fp-search input{box-sizing:border-box;width:240px;height:42px;padding:0 12px 0 36px;border:1px solid var(--rule);background:#fff;color:var(--ink);font:14px 'Inter Tight',system-ui,sans-serif;border-radius:0;outline:none;transition:border-color .15s,box-shadow .15s}

#fpView .fp-search input:focus{border-color:var(--fp-ora);box-shadow:0 0 0 3px #f0562826}
#fpView .fp-empty{padding:28px 0;font-size:15px;color:var(--muted)}
#fpView .fp-main{transition:grid-template-columns .3s ease}
#fpView .fp-layout{display:grid;grid-template-columns:300px minmax(0,1fr);gap:24px;align-items:start;margin-top:28px;transition:grid-template-columns .3s ease}
#fpView .fp-layout.shut{grid-template-columns:52px minmax(0,1fr)}
#fpView .fp-layout .fp-stage{margin-top:0;min-width:0}
#fpView .fp-main.nosel{grid-template-columns:minmax(0,1fr)}
#fpView .fp-main.nosel #fpPanel{display:none}
#fpView .fp-main{grid-template-columns:320px minmax(0,1fr)}
#fpView .fp-panel.how h2{padding-right:44px}
#fpView .fp-panel.shut{padding:0;box-shadow:none;background:#fff;border-color:var(--fp-edge);overflow:visible}
#fpView .fp-open{display:flex;flex-direction:column;align-items:center;gap:14px;width:100%;padding:14px 0 18px;border:0;background:transparent;color:var(--ink);cursor:pointer;font:500 14px 'Inter Tight',system-ui,sans-serif;transition:background .15s,color .15s}
#fpView .fp-open:hover{background:var(--paper);color:var(--fp-ora)}
#fpView .fp-open:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
#fpView .fp-open .ic{width:30px;height:30px;display:flex;align-items:center;justify-content:center;border:1px solid var(--rule);border-radius:50%;font-weight:600}
#fpView .fp-open .vt{writing-mode:vertical-rl;transform:rotate(180deg);letter-spacing:.01em;white-space:nowrap}
@media (max-width:900px){#fpView .fp-layout,#fpView .fp-layout.shut{grid-template-columns:minmax(0,1fr)}#fpView .fp-main{grid-template-columns:minmax(0,1fr)}#fpView .fp-open{flex-direction:row;justify-content:center;padding:12px}#fpView .fp-open .vt{writing-mode:horizontal-tb;transform:none}}
#fpView .fp-bar{display:flex;flex-wrap:wrap;align-items:flex-start;gap:14px 28px;margin-top:24px;padding:20px 22px;background:#fff;border:1px solid var(--fp-edge)}
#fpView .fp-grp{display:flex;flex-direction:column;gap:7px}
#fpView .fp-lab{font-family:'JetBrains Mono',monospace;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
#fpView .fp-seg{display:inline-flex}
#fpView .fp-seg button{box-sizing:border-box;min-height:42px;padding:0 16px;margin-left:-1px;border:1px solid var(--rule);background:var(--paper);color:var(--ink);font:14px 'Inter Tight',system-ui,sans-serif;cursor:pointer;transition:background .2s,border-color .2s}
#fpView .fp-seg button:first-child{margin-left:0}
#fpView .fp-seg button:hover{border-color:var(--ink);background:#fff;position:relative;z-index:1}
#fpView .fp-seg button[aria-pressed=true]{border:2px solid var(--fp-ora);background:#fff;padding:0 15px;position:relative;z-index:2}
#fpView .fp-seg button:focus-visible,#fpView .fp-card:focus-visible,#fpView .fp-chip:focus-visible,#fpView .fp-clear:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#fpView .fp-chk{display:inline-flex;align-items:center;gap:8px;min-height:42px;font-size:14px;color:var(--body);cursor:pointer}
#fpView .fp-chk input{width:18px;height:18px;margin:0;accent-color:var(--fp-ora)}
#fpView .fp-count{margin-left:auto;align-self:flex-end;line-height:42px;font-size:14px;color:var(--muted)}
#fpView .fp-main{display:grid;grid-template-columns:330px minmax(0,1fr);gap:24px;align-items:start;margin-top:20px}
#fpView .fp-panel{position:sticky;top:16px;max-height:calc(100vh - 32px);overflow-y:auto;overscroll-behavior:contain;background:var(--paper);border:1px solid var(--rule);padding:22px;box-shadow:0 2px 4px #1414140d,0 12px 32px #1414141f}
#fpView .fp-panel h2{margin:0;font-family:'Inter Tight',system-ui,sans-serif;font-weight:600;font-size:clamp(24px,2vw,30px);line-height:1.08;letter-spacing:-.02em;color:var(--fp-ora)}
#fpView .fp-panel p{margin:10px 0 0;font-size:15px;line-height:1.5;color:var(--ink)}
#fpView .fp-panel.sel h2{padding-right:44px}
#fpView .fp-x{position:absolute;top:14px;right:14px;width:36px;height:36px;display:flex;align-items:center;justify-content:center;border:1px solid var(--rule);background:#fff;color:var(--ink);cursor:pointer;transition:border-color .15s,background .15s,color .15s}
#fpView .fp-x:hover{border-color:var(--ink);background:var(--ink);color:var(--paper)}
#fpView .fp-x:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#fpView .fp-photo{margin:12px 0 0}
#fpView .fp-photo img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border:1px solid var(--rule)}
#fpView .fp-photo figcaption{margin-top:4px;font-size:11.5px;color:var(--muted)}
#fpView .fp-led{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin-top:12px;font-size:15px;color:var(--ink)}
#fpView .fp-pill{display:inline-flex;align-items:center;gap:7px;padding:5px 12px 5px 10px;border:1px solid var(--c);border-radius:999px;background:color-mix(in srgb,var(--c) 12%,#fff);font-size:13px;font-weight:600;color:var(--ink)}
#fpView .fp-pill i{width:9px;height:9px;border-radius:50%;background:var(--c)}
#fpView .fp-go{display:flex;align-items:center;justify-content:center;gap:8px;margin-top:14px;min-height:46px;padding:0 18px;background:var(--ink);color:var(--paper);font:500 15px 'Inter Tight',system-ui,sans-serif;text-decoration:none;border:1px solid var(--ink);transition:background .2s,border-color .2s}
#fpView .fp-go:hover{background:var(--fp-ora);border-color:var(--fp-ora)}
#fpView .fp-go:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#fpView .fp-meta{margin-top:6px;font-size:14px;color:var(--muted)}
#fpView .fp-big{overflow:visible;display:block;width:100%;max-width:300px;aspect-ratio:1/1;margin:12px auto 4px}
#fpView .fp-key{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:13px;color:var(--body)}
#fpView .fp-key i{display:inline-block;width:18px;height:0;border-top:2px solid;vertical-align:4px;margin-right:7px}
#fpView .fp-lst{margin-top:16px}
#fpView .fp-lst>b{display:block;margin-bottom:8px;font-family:'Inter Tight',system-ui,sans-serif;font-size:16px;font-weight:600}
#fpView .fp-chip{display:inline-flex;align-items:center;gap:6px;margin:0 6px 6px 0;padding:6px 12px;border:1px solid var(--fp-line);border-radius:999px;background:#fff;color:var(--body);font:13px 'Inter Tight',system-ui,sans-serif;cursor:pointer;transition:border-color .15s}
#fpView .fp-chip:hover{border-color:var(--ink)}
#fpView .fp-chip span{font-weight:600;color:var(--ink)}
#fpView .fp-clear{margin-top:12px;min-height:42px;padding:0 18px;border:1px solid var(--ink);background:transparent;color:var(--ink);font:14px 'Inter Tight',system-ui,sans-serif;cursor:pointer}
#fpView .fp-clear:hover{background:var(--ink);color:var(--paper)}
#fpView .fp-note{margin-top:18px;padding-top:14px;border-top:1px solid var(--rule);font-size:13px;line-height:1.45;color:var(--muted)}
#fpView .fp-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(124px,1fr));gap:10px}
#fpView .fp-gh{grid-column:1/-1;display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 12px;margin:26px 0 2px;padding-bottom:8px;border-bottom:1px solid var(--rule)}
#fpView .fp-gh:first-child{margin-top:0}
#fpView .fp-gh h3{margin:0;font-family:'Inter Tight',system-ui,sans-serif;font-size:20px;font-weight:600;letter-spacing:-.02em;color:var(--ink)}
#fpView .fp-gh span{font-size:13px;color:var(--muted)}
#fpView .fp-card{box-sizing:border-box;display:flex;flex-direction:column;gap:2px;padding:8px 8px 10px;background:#fff;border:1px solid var(--fp-line);text-align:left;font:inherit;color:inherit;cursor:pointer;transition:transform .2s,box-shadow .2s,border-color .2s}
#fpView .fp-card:hover{border-color:var(--ink);transform:translateY(-2px);box-shadow:0 8px 20px #14141414}
#fpView .fp-card.on{border:2px solid var(--fp-ora);padding:7px 7px 9px;box-shadow:0 8px 22px #f0562824}
#fpView .fp-card svg{display:block;width:100%;aspect-ratio:1/1}
#fpView .fp-nm{font-family:'Inter Tight',system-ui,sans-serif;font-size:13.5px;line-height:1.25;color:var(--ink);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#fpView .fp-sub{font-size:12.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#fpView .fp-sim{font-weight:600;color:var(--fp-ora)}
#fpView .fp-fig{position:relative;height:min(72vh,680px);min-height:420px;background:#fff;border:1px solid var(--fp-edge)}
#fpView .fp-fig>svg{position:absolute;inset:0;width:100%;height:100%}
#fpView .fp-tip{position:absolute;z-index:3;width:156px;padding:8px;background:#fff;border:1px solid var(--ink);font-size:13px;pointer-events:none;box-shadow:0 10px 28px rgba(0,0,0,.14)}
#fpView .fp-tip svg{display:block;width:100%;aspect-ratio:1/1}
#fpView .fp-mapkey{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:12px;font-size:13px;color:var(--body)}
#fpView .fp-mapkey i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
#fpView svg text{font-family:'Inter Tight',system-ui,sans-serif}
@media (max-width:900px){#fpView .fp-main{grid-template-columns:minmax(0,1fr)}#fpView .fp-panel{position:static;max-height:none;overflow:visible}#fpView .fp-count{margin-left:0;width:100%}}
@media (max-width:600px){#fpView .fp-grid{grid-template-columns:repeat(auto-fill,minmax(100px,1fr))}#fpView .fp-seg button{padding:0 11px}#fpView .fp-seg button[aria-pressed=true]{padding:0 10px}}
/* heat-map-style stage, modes and search pill */
#fpView .fp-stage{margin-top:28px;padding:28px;background:#fff;border:1px solid var(--fp-edge);box-shadow:0 2px 4px #1414140a,0 20px 56px #14141417}
#fpView .fp-mk{display:block;margin-bottom:10px;font-size:13px;font-weight:500;color:var(--muted)}
#fpView .fp-modes{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
#fpView .fp-mode{display:flex;flex-direction:column;gap:4px;box-sizing:border-box;text-align:left;padding:14px 16px 16px;border:1px solid var(--rule);background:var(--paper);color:var(--ink);font-family:'Inter Tight',system-ui,sans-serif;cursor:pointer;transition:transform .2s,box-shadow .2s,background .2s,border-color .2s}
#fpView .fp-mode:hover{transform:translateY(-2px);border-color:var(--ink);background:#fff;box-shadow:0 8px 20px #14141414}
#fpView .fp-mode[aria-pressed=true]{border:2px solid var(--fp-ora);background:#fff;padding:13px 15px 15px;box-shadow:0 8px 22px #f0562824}
#fpView .fp-mode:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#fpView .fp-mode .t{display:flex;align-items:center;min-height:26px}
#fpView .fp-mode .t b{font-size:20px;font-weight:400;letter-spacing:-.02em}
#fpView .fp-mode[aria-pressed=true] .t b{font-weight:600}
#fpView .fp-mode .t i{display:inline-flex;align-items:center;gap:5px;height:26px;padding:0 8px;border:1px solid var(--ink);background:#fff}
#fpView .fp-mode[aria-pressed=true] .t i{border-color:var(--fp-ora)}
#fpView .fp-mode .t s{display:block;width:12px;height:9px;border:2px solid var(--c);background:var(--cf)}
#fpView .fp-mode .q{font-size:14px;line-height:1.45;color:var(--muted)}
#fpView .fp-mode[aria-pressed=true] .q{color:var(--body)}
#fpView .fp-voices .fp-legend{margin-top:10px}
#fpView .fp-bar{display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px;margin-top:18px;padding:16px 0;background:transparent;border:0;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
#fpView .fp-bar .fp-grp{flex-direction:row;align-items:center;gap:10px}
#fpView .fp-lab{font-family:'Inter Tight',system-ui,sans-serif;font-size:13px;font-weight:500;letter-spacing:0;text-transform:none;color:var(--muted)}
#fpView .fp-count{margin-left:auto;align-self:center;line-height:1.4;font-size:14px}
#fpView .fp-search{position:relative;display:flex;align-items:center}
#fpView .fp-search svg{position:absolute;left:16px;color:var(--ink);pointer-events:none}
#fpView .fp-search input{box-sizing:border-box;width:280px;height:46px;padding:0 18px 0 42px;border:2px solid var(--fp-ora);border-radius:999px;background:#fff;color:var(--ink);font:500 15px 'Inter Tight',system-ui,sans-serif;outline:none;transition:background .15s,box-shadow .15s}
#fpView .fp-search input::placeholder{color:var(--ink);opacity:1}
#fpView .fp-search input:hover,#fpView .fp-search input:focus:hover{background:#fde4d9}
#fpView .fp-search input:focus{background:#fff;box-shadow:none}
#fpView .fp-search input:focus::placeholder{color:var(--muted)}
#fpView .fp-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
#fpView .fp-stage .fp-main{margin-top:20px}
#fpView .fp-stage .fp-card{background:#fff}
@media (max-width:760px){#fpView .fp-modes{grid-template-columns:minmax(0,1fr)}#fpView .fp-stage{padding:16px}#fpView .fp-search,#fpView .fp-search input{width:100%}#fpView .fp-count{margin-left:0}}
/* compact voices, frame holds controls only */
#fpView .fp-right{min-width:0}
#fpView .fp-stage{padding:20px 24px}
#fpView .fp-voices{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px}
#fpView .fp-voices .fp-mk{margin:0;font-size:13px}
#fpView .fp-modes{display:flex;flex-wrap:wrap;gap:8px}
#fpView .fp-mode{min-width:104px;padding:9px 18px;align-items:center}
#fpView .fp-mode[aria-pressed=true]{padding:8px 17px}
#fpView .fp-mode .t{min-height:0;justify-content:center}
#fpView .fp-mode .t b{font-size:16px}
#fpView .fp-voices .fp-legend{margin:0 0 0 4px}
#fpView .fp-stage .fp-bar{margin-top:16px;padding:16px 0 0;border-bottom:0}
#fpView .fp-right .fp-main{margin-top:24px}
@media (max-width:760px){#fpView .fp-mode{flex:1 1 0;min-width:0;padding:9px 10px}#fpView .fp-mode[aria-pressed=true]{padding:8px 9px}#fpView .fp-voices .fp-mk{width:100%}}
#fpView .fp-mode .t .fp-bsw{display:inline-flex;align-items:center;gap:10px;margin-left:12px;font-size:12.5px;font-weight:400;color:var(--muted)}
#fpView .fp-mode .t .fp-bsw span{display:inline-flex;align-items:center;gap:4px}
#fpView .fp-mode .t .fp-bsw i{display:block;flex:none;box-sizing:border-box;width:8px;height:8px;padding:0;border:1.5px solid var(--c);background:var(--cf)}
#fpView .fp-mode[aria-pressed=true] .t .fp-bsw{color:var(--body)}
#fpView .fp-voices .fp-search{margin-left:auto}
#fpView .fp-search input{height:48px;font-size:15px;font-weight:500;cursor:pointer}
#fpView .fp-search input:focus{cursor:text}
#fpView .fp-search input{-webkit-appearance:none;appearance:none;transition:none}
#fpView .fp-search input:hover{border-color:var(--fp-ora);background:#fde4d9}
#fpView .fp-maptg .t{gap:8px}
#fpView .fp-maptg svg{color:var(--muted)}
#fpView .fp-maptg[aria-pressed=true] svg{color:var(--fp-ora)}
@media (max-width:760px){#fpView .fp-voices .fp-search{margin-left:0;flex:1 1 100%}}
#fpView .fp-maptg:hover,#fpView .fp-maptg[aria-pressed=true]:hover{transform:none;background:#fde4d9;border-color:var(--fp-ora);box-shadow:inset 0 0 0 1px var(--fp-ora)}
#fpView .fp-maptg[aria-pressed=true]:hover{box-shadow:none}
#fpView .fp-maptg:hover svg{color:var(--fp-ora)}
#fpView .fp-close{width:auto;min-width:36px;padding:0 10px;gap:0;justify-content:flex-start;overflow:hidden;transition:background .25s ease,border-color .25s ease,color .25s ease,gap .3s cubic-bezier(.3,.7,.2,1),padding .3s cubic-bezier(.3,.7,.2,1)}
#fpView .fp-close svg{flex:none;transition:transform .3s cubic-bezier(.3,.7,.2,1)}
#fpView .fp-close .lbl{max-width:0;opacity:0;white-space:nowrap;font:500 13.5px 'Inter Tight',system-ui,sans-serif;transition:max-width .3s cubic-bezier(.3,.7,.2,1),opacity .2s ease .05s}
#fpView .fp-close:hover,#fpView .fp-close:focus-visible{background:var(--ink);border-color:var(--ink);color:#fff;gap:7px;padding:0 14px 0 10px}
#fpView .fp-close:hover .lbl,#fpView .fp-close:focus-visible .lbl{max-width:60px;opacity:1}
#fpView .fp-close:hover svg{transform:translateX(-2px)}
@media (prefers-reduced-motion:reduce){#fpView .fp-close,#fpView .fp-close svg,#fpView .fp-close .lbl{transition:none}}
#fpView .fp-key2{display:flex;gap:18px;margin:14px 0 0 2px;font-size:13px;color:var(--body)}
#fpView .fp-key2[hidden]{display:none}
#fpView .fp-key2 i{box-sizing:border-box;width:10px;height:10px;border:1.5px solid var(--c);background:var(--cf)}
#fpView .fp-right .fp-key2 + .fp-main{margin-top:14px}
#fpView #fpSortG.off{opacity:.45}
#fpView #fpSortG.off .fp-seg button{cursor:not-allowed;pointer-events:none}
#fpView .fp-panel .fp-cta{color:var(--fp-ora);font-weight:600;background:linear-gradient(transparent 62%,#f056282e 62%);padding:0 2px}
#fpView .fp-w{font-weight:600}
#fpView .fp-w.pub{color:#d45a7a}
#fpView .fp-w.exp{color:#d49a00}
#fpView .fp-sub{display:flex;align-items:center;justify-content:space-between;gap:10px 24px;flex-wrap:wrap;margin-top:16px}
#fpView .fp-sub[hidden],#fpView .fp-hint[hidden]{display:none}
#fpView .fp-hint{margin:0;font-size:15px;color:var(--body)}
#fpView .fp-cta{color:var(--fp-ora);font-weight:600;background:linear-gradient(transparent 62%,#f056282e 62%);padding:0 2px}
#fpView .fp-sub .fp-key2{margin:0 0 0 auto;gap:20px;font-size:14.5px}
#fpView .fp-sub .fp-key2 span{gap:8px}
#fpView .fp-sub .fp-key2 i{width:13px;height:13px;border-width:2px}
#fpView .fp-right .fp-sub + .fp-main{margin-top:14px}
/* how to read it: horizontal, expands downward */
#fpView .fp-layout,#fpView .fp-layout.shut{display:block}
#fpView .fp-howc{margin-bottom:20px;background:var(--paper);border:1px solid var(--rule);box-shadow:0 2px 4px #1414140d,0 12px 32px #1414141a}
#fpView .fp-howhd{position:relative;display:flex;align-items:center}
#fpView .fp-howtg{flex:1;display:flex;align-items:center;gap:12px;min-height:56px;padding:0 64px 0 20px;border:0;background:transparent;color:var(--ink);text-align:left;cursor:pointer;font:500 17px 'Inter Tight',system-ui,sans-serif;transition:background .15s}
#fpView .fp-howtg:hover{background:#fff}
#fpView .fp-howtg:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
#fpView .fp-howtg .ic{flex:none;width:28px;height:28px;display:flex;align-items:center;justify-content:center;border:1px solid var(--rule);border-radius:50%;background:#fff;font-weight:600;font-size:14px}
#fpView .fp-howtg .tt{transition:color .25s}
#fpView .fp-howtg .chev{margin-left:auto;color:var(--muted);transition:transform .35s cubic-bezier(.3,.7,.2,1),opacity .2s}
#fpView .fp-howc.open .fp-howtg{cursor:default;pointer-events:none}
#fpView .fp-howc.open .fp-howtg .tt{color:var(--fp-ora);font-weight:600;font-size:20px}
#fpView .fp-howc.open .fp-howtg .chev{opacity:0;transform:rotate(180deg)}
#fpView .fp-howhd .fp-close{position:absolute;top:50%;right:14px;transform:translateY(-50%);opacity:0;visibility:hidden;transition:opacity .2s,visibility .2s,background .25s,border-color .25s,color .25s,gap .3s cubic-bezier(.3,.7,.2,1),padding .3s cubic-bezier(.3,.7,.2,1)}
#fpView .fp-howc.open .fp-howhd .fp-close{opacity:1;visibility:visible}
#fpView .fp-howbody{display:grid;grid-template-rows:0fr;transition:grid-template-rows .4s cubic-bezier(.3,.7,.2,1)}
#fpView .fp-howc.open .fp-howbody{grid-template-rows:1fr}
#fpView .fp-howin{overflow:hidden;min-height:0;padding:0 20px;opacity:0;transition:opacity .25s ease,padding .4s cubic-bezier(.3,.7,.2,1)}
#fpView .fp-howc.open .fp-howin{opacity:1;padding:2px 20px 18px;transition-delay:.08s,0s}
#fpView .fp-howcols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 40px}
#fpView .fp-howcols p{margin:0;font-size:15px;line-height:1.55;color:var(--ink)}
#fpView .fp-howin .fp-note{margin-top:14px;padding-top:12px}
@media (max-width:760px){#fpView .fp-howcols{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){#fpView .fp-howbody,#fpView .fp-howin,#fpView .fp-howtg .chev{transition:none}}
#fpView .fp-hint{font-size:17px;font-weight:500;color:var(--ink)}
#fpView .fp-hint b{font-weight:700}
#fpView .fp-howc{max-width:250px;transition:max-width .45s cubic-bezier(.3,.7,.2,1)}
#fpView .fp-howc.open{max-width:100%}
#fpView .fp-howtg{padding-right:20px;white-space:nowrap}
#fpView .fp-howc.open .fp-howtg{padding-right:64px}
#fpView .fp-howc.open .fp-howtg .tt{color:var(--ink)}
#fpView .fp-howcols{grid-template-columns:minmax(0,1fr);max-width:760px;gap:10px}
#fpView .fp-right > .fp-hint{margin:0 0 14px}
#fpView .fp-sub .fp-key2{margin-left:auto}
/* help buttons beside the frame, dialogs */
#fpView .fp-ctlrow{display:grid;grid-template-columns:auto minmax(0,1fr);gap:16px;align-items:start}
#fpView .fp-ctlrow .fp-stage{margin-top:0}
#fpView .fp-help{display:flex;flex-direction:column;gap:10px}
#fpView .fp-helpbtn{display:flex;align-items:center;gap:10px;min-height:52px;padding:0 18px 0 14px;border:1px solid var(--rule);background:var(--paper);color:var(--ink);font:500 15px 'Inter Tight',system-ui,sans-serif;text-align:left;white-space:nowrap;cursor:pointer;box-shadow:0 2px 4px #1414140d,0 10px 24px #14141414;transition:transform .2s,box-shadow .2s,background .2s,border-color .2s}
#fpView .fp-helpbtn:hover{transform:translateY(-2px);background:#fff;border-color:var(--ink);box-shadow:0 8px 20px #14141414}
#fpView .fp-helpbtn:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#fpView .fp-helpbtn .ic{flex:none;width:26px;height:26px;display:flex;align-items:center;justify-content:center;border:1px solid var(--rule);border-radius:50%;background:#fff;font-size:13px;font-weight:600}
@media (max-width:900px){#fpView .fp-ctlrow{grid-template-columns:minmax(0,1fr)}#fpView .fp-help{flex-direction:row;flex-wrap:wrap}}
#fpView .fp-dlg{width:min(560px,calc(100vw - 32px));max-height:calc(100vh - 48px);padding:0;border:1px solid var(--fp-edge);background:var(--paper);color:var(--ink);box-shadow:0 24px 64px #1414143d}
#fpView .fp-dlg-dims{width:min(720px,calc(100vw - 32px))}
#fpView .fp-dlg[open]{animation:fpDlgIn .28s cubic-bezier(.2,.8,.2,1)}
#fpView .fp-dlg::backdrop{background:#14141466;animation:fpFade .25s ease}
@keyframes fpDlgIn{from{opacity:0;transform:translateY(12px) scale(.98)}to{opacity:1;transform:none}}
@keyframes fpFade{from{opacity:0}to{opacity:1}}
#fpView .fp-dlg-in{position:relative;padding:24px 26px 26px}
#fpView .fp-dlg-hd h2{margin:0;padding-right:110px;font-family:'Inter Tight',system-ui,sans-serif;font-weight:600;font-size:24px;letter-spacing:-.02em;line-height:1.15}
#fpView .fp-dlg .fp-x{top:20px;right:20px}
#fpView .fp-dlg-bd p{margin:14px 0 0;font-size:16px;line-height:1.55}
#fpView .fp-dlg-sub{margin:8px 0 0;font-size:15px;line-height:1.5;color:var(--body)}
#fpView .fp-dims{list-style:none;margin:18px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px;border-top:1px solid var(--ink)}
#fpView .fp-dims li{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid var(--rule)}
#fpView .fp-dims i{flex:none;width:14px;height:14px;margin-top:3px;border-radius:50%;background:var(--c)}
#fpView .fp-dims b{display:block;font-family:'Inter Tight',system-ui,sans-serif;font-weight:600;font-size:16px;color:var(--ink)}
#fpView .fp-dims span{display:block;margin-top:2px;font-size:13.5px;line-height:1.45;color:var(--body)}
#fpView .fp-more{margin-top:20px;align-self:flex-start;display:inline-flex}
@media (max-width:640px){#fpView .fp-dims{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){#fpView .fp-dlg[open],#fpView .fp-dlg::backdrop{animation:none}}
#fpView .fp-help .fp-key2{margin:4px 0 0 2px;gap:18px;font-size:14.5px}
#fpView .fp-help .fp-key2 span{display:inline-flex;align-items:center;gap:8px}
#fpView .fp-help .fp-key2 span[hidden]{display:none}
#fpView .fp-help .fp-key2 i{width:13px;height:13px;border-width:2px}
#fpView .fp-ctlrow + .fp-main{margin-top:24px}
#fpView .fp-ctlrow{align-items:stretch}
#fpView .fp-help{justify-content:stretch}
#fpView .fp-help .fp-helpbtn{flex:1 1 0;min-height:52px}
#fpView .fp-mode,#fpView .fp-mode[aria-pressed=true]{min-width:0;min-height:42px;box-sizing:border-box}
#fpView .fp-modes .fp-mode{padding:0 16px}
#fpView .fp-modes .fp-mode[aria-pressed=true]{padding:0 15px}
#fpView .fp-modes .fp-mode .t b{font-size:14px;font-weight:400}
#fpView .fp-modes .fp-mode[aria-pressed=true] .t b{font-weight:400}
#fpView .fp-key3{display:flex;gap:18px;margin:16px 0 0 2px;font-size:14.5px;color:var(--body)}
#fpView .fp-key3[hidden]{display:none}
#fpView .fp-key3 span{display:inline-flex;align-items:center;gap:8px}
#fpView .fp-key3 span[hidden]{display:none}
#fpView .fp-key3 i{box-sizing:border-box;width:13px;height:13px;border:2px solid var(--c);background:var(--cf)}
#fpView .fp-key3 + .fp-main{margin-top:14px}
@media (max-width:900px){#fpView .fp-help .fp-helpbtn{flex:0 1 auto}}
#fpView .fp-modes .fp-mode,#fpView .fp-modes .fp-mode[aria-pressed=true]{display:inline-flex;flex-direction:row;align-items:center;justify-content:center;height:42px;min-height:42px}
#fpView .fp-modes .fp-mode .t{min-height:0;line-height:1}

#fpView .fp-ctlrow{align-items:center}
#fpView .fp-help{align-self:center;justify-content:center}
#fpView .fp-help .fp-helpbtn{flex:none;min-height:44px;height:44px}

#fpView .fp-ctlrow{align-items:stretch}
#fpView .fp-help{align-self:stretch;width:200px;justify-content:space-between;gap:10px}
#fpView .fp-help .fp-hint{margin:0;font-size:15px;line-height:1.4;font-weight:500;color:var(--ink)}
#fpView .fp-help .fp-hint[hidden]{visibility:hidden;display:block}
#fpView .fp-help .fp-helpbtn{width:100%}
#fpView .fp-key4{display:flex;gap:16px;margin:0 0 0 6px;font-size:14px;color:var(--body)}
#fpView .fp-key4[hidden]{display:none}
#fpView .fp-key4 span{display:inline-flex;align-items:center;gap:7px}
#fpView .fp-key4 span[hidden]{display:none}
#fpView .fp-key4 i{box-sizing:border-box;width:12px;height:12px;border:2px solid var(--c);background:var(--cf)}
@media (max-width:900px){#fpView .fp-help{width:auto}#fpView .fp-help .fp-hint{width:100%}#fpView .fp-help .fp-helpbtn{width:auto}}

/* intro row with help buttons; frame full width */
#fpView .fp-introrow{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:16px 32px}
#fpView .fp-introrow > p{margin:14px 0 0;max-width:620px;font-size:16px;line-height:1.5;color:var(--body)}
#fpView .fp-introrow .fp-help{flex-direction:row;align-self:flex-end;width:auto;gap:10px}
#fpView .fp-introrow .fp-help .fp-helpbtn{width:auto;height:44px;min-height:44px;padding:0 18px 0 12px;font-size:14.5px;box-shadow:none}
#fpView .fp-introrow .fp-help .fp-helpbtn:hover{box-shadow:0 8px 20px #14141414}
#fpView .fp-ctlrow{display:block;margin-top:24px}
#fpView .fp-layout{margin-top:0}
#fpView .fp-stage{padding:18px 22px}
#fpView .fp-voices{gap:10px 16px}
#fpView .fp-voices .fp-mk,#fpView .fp-bar .fp-lab{width:64px;flex:none}
#fpView .fp-key4{margin-left:10px;padding-left:16px;border-left:1px solid var(--rule);height:24px;align-items:center}
#fpView .fp-stage .fp-bar{margin-top:14px;padding-top:14px}
#fpView .fp-ctlrow + .fp-main{margin-top:24px}
@media (max-width:760px){#fpView .fp-introrow .fp-help{flex-wrap:wrap}#fpView .fp-key4{border-left:0;padding-left:0;margin-left:0}}

#fpView .fp-viewrow{display:flex;justify-content:flex-end;margin-top:16px}
#fpView .fp-viewrow .fp-maptg{display:inline-flex;align-items:center;height:42px;padding:0 16px;background:#fff;box-shadow:0 2px 4px #1414140d}
#fpView .fp-viewrow .fp-maptg[aria-pressed=true]{padding:0 15px}
#fpView .fp-viewrow .fp-maptg .t b{font-size:14.5px}
#fpView .fp-viewrow + .fp-main{margin-top:8px}

#fpView .fp-viewrow{position:relative;z-index:2;margin-top:22px;margin-bottom:-42px;pointer-events:none}
#fpView .fp-viewrow .fp-maptg{pointer-events:auto}
#fpView .fp-viewrow + .fp-main{margin-top:0}
#fpView .fp-main .fp-gh:first-child{min-height:42px;align-items:center;padding-right:180px}
#fpView.is-map .fp-viewrow{margin-bottom:12px}
#fpView .fp-main:not(.nosel) .fp-gh:first-child{padding-right:180px}

/* help popovers: speech bubbles from their buttons */
#fpView .fp-dlg{position:fixed;inset:auto;margin:0;width:min(420px,calc(100vw - 24px));max-height:none;overflow:visible;padding:0;border:1px solid var(--fp-edge);background:#fff;box-shadow:0 18px 48px #14141433;transform-origin:var(--ax,90%) 0}
#fpView .fp-dlg-dims{width:min(600px,calc(100vw - 24px))}
#fpView .fp-dlg::before{content:'';position:absolute;top:-8px;left:calc(var(--ax,90%) - 8px);width:14px;height:14px;background:#fff;border-left:1px solid var(--fp-edge);border-top:1px solid var(--fp-edge);transform:rotate(45deg)}
#fpView .fp-dlg::backdrop{background:#14141429}
#fpView .fp-dlg[open]{animation:fpPop .22s cubic-bezier(.2,.8,.2,1)}
@keyframes fpPop{from{opacity:0;transform:translateY(-6px) scale(.97)}to{opacity:1;transform:none}}
#fpView .fp-dlg-in{position:relative;padding:20px 22px 22px;overflow:auto;overscroll-behavior:contain}
#fpView .fp-dlg-hd h2{padding-right:40px;font-size:20px}
#fpView .fp-dlg-bd p{margin:10px 0 0;font-size:15px}
#fpView .fp-dx{position:absolute;top:14px;right:14px;width:32px;height:32px;display:flex;align-items:center;justify-content:center;border:1px solid var(--rule);background:#fff;color:var(--ink);cursor:pointer;transition:border-color .15s}
#fpView .fp-dx:hover{border-color:var(--ink)}
#fpView .fp-dx:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#fpView .fp-dlg-hd h2.fp-fwtitle{font-family:'Inter Tight',system-ui,sans-serif;font-weight:300;font-size:34px;line-height:1;letter-spacing:-.04em}
#fpView .fp-fwtitle em{font-family:'Instrument Serif',Georgia,serif;font-style:italic;font-weight:400;font-size:1.08em;letter-spacing:-.01em}
#fpView .fp-dlg-dims .fp-dlg-sub{font-size:14px;margin-top:10px}
#fpView .fp-dlg-dims .fp-dims{margin-top:14px;gap:0 22px}
#fpView .fp-dlg-dims .fp-dims li{padding:9px 0}
#fpView .fp-dlg-dims .fp-dims b{font-size:15px}
#fpView .fp-dlg-dims .fp-dims span{font-size:13px}
#fpView .fp-more{display:inline-flex;align-items:center;gap:8px;margin-top:18px;height:44px;padding:0 20px;border:2px solid var(--fp-ora);border-radius:999px;background:#fff;color:var(--ink);font:500 14.5px 'Inter Tight',system-ui,sans-serif;text-decoration:none;transition:background .15s}
#fpView .fp-more:hover{background:#fde4d9}
#fpView .fp-more:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
@media (prefers-reduced-motion:reduce){#fpView .fp-dlg[open]{animation:none}}

/* ten values bubble: wider, shorter */
#fpView .fp-dlg-dims{width:min(880px,calc(100vw - 24px))}
#fpView .fp-dlg-dims .fp-dims{grid-template-columns:repeat(3,minmax(0,1fr));gap:0 22px}
#fpView .fp-dlg-dims .fp-dims li{padding:8px 0}
#fpView .fp-dlg-hd h2.fp-fwtitle{font-size:28px}
@media (max-width:820px){#fpView .fp-dlg-dims .fp-dims{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:560px){#fpView .fp-dlg-dims .fp-dims{grid-template-columns:1fr}}
/* how to read it view tag */
#fpView .fp-vtag{display:inline-flex;align-items:center;margin-left:8px;padding:3px 10px;border-radius:999px;font-size:13px;font-weight:500;letter-spacing:0;vertical-align:3px;border:1px solid var(--rule);color:var(--body);background:var(--paper)}
#fpView .fp-vtag.pub{border-color:#d45a7a;color:#b23f5f;background:#fbe9ee}
#fpView .fp-vtag.exp{border-color:#e0a714;color:#8a6400;background:#fdf3d6}
/* count below the frame, toggle back in the bar */
#fpView .fp-viewrow .fp-count{margin:0;line-height:42px;font-size:14px;color:var(--muted);pointer-events:auto}
#fpView .fp-bar .fp-maptg{margin-left:auto;display:inline-flex;align-items:center;height:42px;padding:0 16px;border:1.5px solid var(--fp-ora);background:#fde4d9;color:var(--ink);box-shadow:none;transform:none}
#fpView .fp-bar .fp-maptg .t b{font-size:14.5px;font-weight:500}
#fpView .fp-bar .fp-maptg svg{color:var(--fp-ora)}
#fpView .fp-bar .fp-maptg:hover{background:#fbd3c2;border-color:var(--fp-ora);box-shadow:none;transform:none}
#fpView .fp-bar .fp-maptg[aria-pressed=true],#fpView .fp-bar .fp-maptg[aria-pressed=true]:hover{background:var(--fp-ora);border:1.5px solid var(--fp-ora);color:#fff;padding:0 16px;box-shadow:none}
#fpView .fp-bar .fp-maptg[aria-pressed=true] svg{color:#fff}

/* ten values as pills */
#fpView .fp-dlg-dims{width:min(470px,calc(100vw - 24px))}
#fpView .fp-pills{list-style:none;margin:16px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
#fpView .fp-pills li{display:inline-flex;align-items:center;gap:8px;padding:7px 14px 7px 11px;border:1.5px solid var(--c);border-radius:999px;background:#fff;font:400 15px 'Inter Tight',system-ui,sans-serif;color:var(--ink)}
#fpView .fp-pills i{width:10px;height:10px;border-radius:50%;background:var(--c)}
#fpView .fp-dlg-dims .fp-dlg-sub{font-size:14px;margin-top:10px}
#fpView .fp-more{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;box-sizing:border-box;margin-top:18px;height:auto;min-height:52px;padding:10px 12px 10px 18px;border:2px solid var(--fp-ora);border-radius:999px;background:#fde4d9;color:var(--ink);text-decoration:none;transition:background .15s}
#fpView .fp-more > span{font-size:13.5px;color:var(--body)}
#fpView .fp-more b{display:inline-flex;align-items:center;gap:8px;padding:8px 16px;border-radius:999px;background:#fff;font:600 14.5px 'Inter Tight',system-ui,sans-serif;white-space:nowrap}
#fpView .fp-more:hover{background:#fbd3c2}
/* shape map view: centre text */
#fpView .fp-bar .fp-maptg{flex-direction:row;justify-content:center;gap:0}
#fpView .fp-bar .fp-maptg .t{display:flex;align-items:center;gap:8px;min-height:0;line-height:1}
#fpView .fp-bar .fp-maptg svg{display:block;flex:none}

/* ten values pills in a neat 3-row rectangle */
#fpView .fp-dlg-dims{width:min(468px,calc(100vw - 24px))}
#fpView .fp-pills{display:flex;flex-direction:column;gap:7px;margin:16px 0 0}
#fpView .fp-prow{display:flex;gap:7px}
#fpView .fp-pill2{flex:1 1 auto;display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:5px 10px;border:1.5px solid var(--c);border-radius:999px;background:#fff;font:400 13.5px/1.2 'Inter Tight',system-ui,sans-serif;color:var(--ink);white-space:nowrap;cursor:default}
#fpView .fp-pill2 i{flex:none;width:8px;height:8px;border-radius:50%;background:var(--c)}
@media (max-width:480px){#fpView .fp-prow{flex-wrap:wrap}}
#fpView .fp-moreq{margin:18px 0 0;font-size:14px;color:var(--body)}
#fpView .fp-more2{display:inline-flex;align-items:center;gap:8px;margin-top:8px;height:44px;padding:0 20px;border:2px solid var(--fp-ora);border-radius:999px;background:#fff;color:var(--ink);font:500 14.5px 'Inter Tight',system-ui,sans-serif;text-decoration:none;transition:background .15s}
#fpView .fp-more2:hover{background:#fde4d9}
#fpView .fp-more2:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
/* shape map view: stronger */
#fpView .fp-bar .fp-maptg,#fpView .fp-bar .fp-maptg:hover,#fpView .fp-bar .fp-maptg[aria-pressed=true],#fpView .fp-bar .fp-maptg[aria-pressed=true]:hover{border-width:2px;padding:0 16px}
#fpView .fp-bar .fp-maptg .t b{font-weight:600;color:var(--ink)}
#fpView .fp-bar .fp-maptg[aria-pressed=true] .t b{color:#fff}
#fpView .fp-bar .fp-maptg svg{width:20px;height:20px}

#fpView .fp-morebox{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px 16px;margin-top:18px;padding:12px 12px 12px 16px;background:#f6f3ee;border:1px solid #ebe6dc}
#fpView .fp-morebox .fp-moreq{margin:0}
#fpView .fp-morebox .fp-more2{margin:0}
#fpView .fp-mapkey{margin:0 0 12px}

/* ten values footer */
#fpView .fp-dfoot{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px 18px;margin-top:20px;padding-top:16px;border-top:1px solid var(--rule)}
#fpView .fp-dfoot p{margin:0;font-size:13.5px;line-height:1.4;color:var(--muted);flex:1 1 180px}
#fpView .fp-dlink{display:inline-flex;align-items:center;gap:8px;height:42px;padding:0 18px;background:var(--ink);color:#fff;font:500 14.5px 'Inter Tight',system-ui,sans-serif;text-decoration:none;transition:background .2s}
#fpView .fp-dlink span{transition:transform .2s}
#fpView .fp-dlink:hover{background:var(--fp-ora)}
#fpView .fp-dlink:hover span{transform:translateX(3px)}
#fpView .fp-dlink:focus-visible{outline:2px solid var(--fp-ora);outline-offset:2px}
/* shape map view: solid orange when off, outlined like other selections when on */
#fpView .fp-bar .fp-maptg,#fpView .fp-bar .fp-maptg:hover{background:var(--fp-ora);border:2px solid var(--fp-ora);color:#fff}
#fpView .fp-bar .fp-maptg:hover{background:#d9481f;border-color:#d9481f}
#fpView .fp-bar .fp-maptg .t b,#fpView .fp-bar .fp-maptg svg{color:#fff}
#fpView .fp-bar .fp-maptg[aria-pressed=true],#fpView .fp-bar .fp-maptg[aria-pressed=true]:hover{background:#fff;border:2px solid var(--fp-ora);color:var(--ink);box-shadow:0 8px 22px #f0562824}
#fpView .fp-bar .fp-maptg[aria-pressed=true] .t b{color:var(--ink)}
#fpView .fp-bar .fp-maptg[aria-pressed=true] svg{color:var(--fp-ora)}
/* how to read it: more breathing room */
#fpView #fpHowDlg{width:min(450px,calc(100vw - 24px))}
#fpView #fpHowDlg .fp-dlg-in{padding:24px 26px 26px}
#fpView #fpHowDlg .fp-dlg-bd p{margin:16px 0 0;font-size:15.5px;line-height:1.65}
#fpView #fpHowDlg .fp-dlg-bd p:first-child{margin-top:14px}
#fpView .fp-vtag.both{border-color:var(--fp-ora);color:#b7411d;background:#fde4d9}

#fpView .fp-mapdesc{margin:0 0 12px;max-width:760px;font-size:15px;line-height:1.55;color:var(--body)}
#fpView .fp-mapkey{display:flex;flex-wrap:nowrap;align-items:center;gap:6px 16px;margin:0 0 14px;padding:9px 14px;border:1px solid var(--rule);background:#fff;font-size:13px;color:var(--body);overflow-x:auto;white-space:nowrap}
#fpView .fp-mapkey .lab{color:var(--muted);padding-right:14px;border-right:1px solid var(--rule)}
#fpView .fp-mapkey span{display:inline-flex;align-items:center}
#fpView .fp-vtag.map{border-color:var(--ink);color:var(--ink);background:#f1ede5}

#fpView .fp-maptitle{margin:0 0 6px;font-family:'Inter Tight',system-ui,sans-serif;font-weight:600;font-size:20px;letter-spacing:-.02em;color:var(--ink)}
#fpView .fp-mapkey{flex-wrap:wrap;overflow:visible;white-space:normal;background:transparent;border:1px solid #ddd8cf;gap:6px 14px;padding:8px 12px;font-size:12.5px}
#fpView .fp-mapkey span{white-space:nowrap}
#fpView .fp-mapkey .lab{padding-right:12px}
#fpView .fp-vtag.map{border-color:var(--fp-ora);color:#b7411d;background:#fde4d9}

#fpView .fp-maptitle{margin:4px 0 8px;font-family:'Inter Tight',system-ui,sans-serif;font-weight:300;font-size:clamp(28px,2.4vw,36px);line-height:1;letter-spacing:-.04em;color:var(--ink)}
#fpView .fp-maptitle em{font-family:'Instrument Serif',Georgia,serif;font-style:italic;font-weight:400;font-size:1.1em;letter-spacing:-.01em}
#fpView .fp-dlink{height:auto;padding:4px 0;background:transparent;color:var(--ink);font-weight:500;border-bottom:1px solid var(--ink);gap:6px}
#fpView .fp-dlink:hover{background:transparent;color:var(--fp-ora);border-bottom-color:var(--fp-ora)}

#fpView .fp-maphd{display:flex;align-items:baseline;flex-wrap:wrap;gap:6px 24px;margin:4px 0 14px}
#fpView .fp-maphd .fp-maptitle{margin:0;flex:none}
#fpView .fp-maphd .fp-mapdesc{margin:0;flex:1 1 320px;max-width:none;font-size:15px}
#fpView .fp-fig + .fp-mapkey{margin:12px 0 0}

#fpView .fp-maphd .fp-maptitle,#fpView .fp-maptitle{font-family:'Inter Tight',system-ui,sans-serif;font-weight:600;font-size:24px;line-height:1.15;letter-spacing:-.02em;color:var(--fp-ora)}
#fpView .fp-bar .fp-maptg[aria-pressed=true] .t b{font-weight:400}
#fpView .fp-dfoot p{font-size:14px;color:var(--body)}

#fpView.wrap{padding-left:clamp(20px,5vw,96px);padding-right:clamp(20px,5vw,96px)}

/* selected building panel: photo, chart first, details after */
#fpView #fpPanel h2{margin:0}
#fpView #fpPanel .fp-photo{margin:10px 0 0}
#fpView #fpPanel .fp-big{margin:8px auto 0}
#fpView #fpPanel .fp-key{margin-top:0;justify-content:center}
#fpView #fpPanel .fp-led{margin-top:14px}
#fpView .fp-pfoot{margin-top:18px;padding-top:14px;border-top:1px solid var(--rule);display:flex;flex-direction:column;gap:10px;align-items:flex-start}
#fpView .fp-pfoot .fp-meta{margin:0;font-size:13px;color:var(--muted)}
#fpView .fp-dlink.fp-plink{display:inline-flex;align-items:center;gap:6px;height:auto;padding:3px 0;background:transparent;color:var(--ink);font:500 14.5px 'Inter Tight',system-ui,sans-serif;text-decoration:none;border-bottom:1px solid var(--ink)}
#fpView .fp-dlink.fp-plink:hover{color:var(--fp-ora);border-bottom-color:var(--fp-ora)}

#fpView #fpPanel .fp-photo{margin:6px 0 0}
#fpView #fpPanel .fp-big{margin:4px auto -34px}
#fpView #fpPanel .fp-key{position:relative;margin-top:0}

#fpView #fpPanel h2{margin:0!important;padding-bottom:0;line-height:1.05}
#fpView #fpPanel .fp-photo{margin:8px 0 0!important;padding:0}
#fpView #fpPanel .fp-photo img{margin:0}
#fpView #fpPanel .fp-big{margin:-18px auto -34px}

#fpView #fpPanel .fp-plink-top{margin-top:8px;font-size:14px}
#fpView #fpPanel .fp-photo{margin-top:12px!important}
/* unified pills: unselected = heat map View B chip */
#fpView .fp-pill2{border-width:1px;background:transparent;font-size:13px}
#fpView .fp-pill2 i{width:8px;height:8px}

/* selected panel: title under the close button, link hugs its text, unselected-style pills */
#fpView .fp-panel.sel{padding-top:62px}
#fpView .fp-panel.sel h2{padding-right:0}
#fpView .fp-panel.sel .fp-x{top:14px;right:14px}
#fpView #fpPanel .fp-plink-top{display:inline-flex;width:max-content;max-width:100%}
#fpView #fpPanel .fp-pill{border-width:1px;background:transparent;font-weight:400}

#fpView #fpPanel .fp-photo{margin-top:6px!important}
#fpView #fpPanel .fp-plink-top{margin-top:16px}

/* panel: hint above chart, led-by sentence, link right after */
#fpView .fp-ohint{display:flex;align-items:center;gap:8px;margin:14px 0 0;padding:8px 10px;background:#fff;border:1px dashed var(--rule);font-size:13px;line-height:1.35;color:var(--body)}
#fpView .fp-ohint svg{flex:none;color:var(--ink)}
#fpView #fpPanel .fp-big{margin:-10px auto -34px}
#fpView .fp-led2{margin:16px 0 0;font-size:15px;line-height:1.6;color:var(--body)}
#fpView .fp-lv{display:inline-flex;align-items:center;gap:6px;font-weight:600;color:var(--ink);white-space:nowrap}
#fpView .fp-lv i{width:9px;height:9px;border-radius:50%;background:var(--c)}
#fpView #fpPanel .fp-plink-top{margin-top:8px}
#fpView #fpPanel .fp-lst:first-of-type{margin-top:22px;padding-top:16px;border-top:1px solid var(--rule)}

#fpView .fp-ohint{padding:6px 9px;font-size:12px;gap:7px;margin-top:12px}
#fpView .fp-ohint svg{width:18px}
#fpView .fp-led2{font-size:13.5px;line-height:1.55;margin-top:14px}
#fpView .fp-lv{gap:5px}
#fpView .fp-lv i{width:8px;height:8px}

#fpView .fp-ohint{font-size:13.5px}

#fpView #fpPanel .fp-big{margin:0 auto -34px}
#fpView .fp-led2 + .fp-ohint{margin-top:10px}
#fpView .fp-maphd .fp-maptitle,#fpView .fp-maptitle{font-family:'Inter Tight',system-ui,sans-serif;font-weight:300;font-size:30px;line-height:1.1;letter-spacing:-.04em;color:var(--ink)}

/* shape map: bold axis words in the explainer */
#fpView .fp-mapdesc b{font-weight:600;color:var(--ink)}
`;

const MARKUP = `
<div class="fp-head">
  <span class="eyebrow">Value shapes</span>
  <h1>Compare buildings by their value shape</h1>
  <div class="fp-introrow">
  <p>Each spider chart shows one building's mix of the <b>ten values</b> people mention about it. Click a chart to compare others to its value distribution.</p>
<div class="fp-help">
  <button type="button" class="fp-helpbtn" id="fpDimBtn" aria-haspopup="dialog"><span class="ic" aria-hidden="true">?</span>The ten values</button>
  <button type="button" class="fp-helpbtn" id="fpHowBtn" aria-haspopup="dialog"><span class="ic" aria-hidden="true">?</span>How to read it</button>
</div>
  </div>
</div>
<div class="fp-layout" id="fpLayout">
<div class="fp-right">
<div class="fp-ctlrow">
<div class="fp-stage">
<div class="fp-voices" role="group" aria-labelledby="fpVoicesL">
  <span class="fp-mk" id="fpVoicesL">Voices</span>
  <div class="fp-modes" id="fpSide">
    <button type="button" class="fp-mode" data-v="both"><span class="t"><b>Both</b></button>
    <button type="button" class="fp-mode" data-v="pub"><span class="t"><b>Public</b></span></button>
    <button type="button" class="fp-mode" data-v="exp"><span class="t"><b>Expert</b></span></button>
  </div>
  <div class="fp-legend fp-key2 fp-key4" id="fpLegend"><span data-k="pub"><i style="--c:var(--fp-pub);--cf:var(--fp-pubf)"></i>Public</span><span data-k="exp"><i style="--c:var(--fp-exp);--cf:var(--fp-expf)"></i>Expert</span></div>
  <div class="fp-search"><label class="fp-sr" for="fpQ">Find a building</label><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg><input id="fpQ" type="search" placeholder="Find a building" autocomplete="off"></div>
  
</div>
<div class="fp-bar" role="group" aria-label="Value shapes controls">
  <div class="fp-grp" id="fpSortG"><span class="fp-lab">Group by</span><div class="fp-seg" id="fpSort"><button type="button" data-v="sim">Shape</button><button type="button" data-v="tier">Popularity</button><button type="button" data-v="type">Use</button><button type="button" data-v="az">A–Z</button></div></div>
  <button type="button" class="fp-mode fp-maptg" id="fpMapTg" aria-pressed="false"><span class="t"><svg width="20" height="20" viewBox="0 0 16 16" aria-hidden="true"><circle cx="4" cy="5" r="1.8" fill="currentColor"/><circle cx="10.5" cy="3.5" r="1.8" fill="currentColor"/><circle cx="7" cy="10" r="1.8" fill="currentColor"/><circle cx="12.5" cy="11.5" r="1.8" fill="currentColor"/></svg><b>Shape map view</b></span></button>
</div>
</div>
</div>
<div class="fp-viewrow">
  <span class="fp-count" id="fpCount"></span>
</div>
<div class="fp-main nosel" id="fpMain">
  <aside class="fp-panel" id="fpPanel" aria-live="polite"></aside>
  <section id="fpOut" aria-label="Building spider charts"></section>
</div>
</div>
</div>
<dialog class="fp-dlg" id="fpHowDlg" aria-labelledby="fpHowDlgT"><div class="fp-dlg-in"><div class="fp-dlg-hd"><h2 id="fpHowDlgT">How to read it <span class="fp-vtag" id="fpHowTag"></span></h2><button type="button" class="fp-dx" data-close aria-label="Close"><svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div><div class="fp-dlg-bd" id="fpHowCols"></div></div></dialog>
<dialog class="fp-dlg fp-dlg-dims" id="fpDimDlg" aria-labelledby="fpDimDlgT"><div class="fp-dlg-in"><div class="fp-dlg-hd"><h2 id="fpDimDlgT" class="fp-fwtitle">Ten value <em>dimensions</em></h2><button type="button" class="fp-dx" data-close aria-label="Close"><svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div><p class="fp-dlg-sub">Every comment and award text is tagged against these ten values. Each keeps its colour across CommonGround.</p><div class="fp-pills" id="fpDims" role="list"></div><div class="fp-dfoot"><p>Want to know more about each value?</p><a class="fp-dlink" id="fpDimMore" href="#framework">Value descriptions <span aria-hidden="true">→</span></a></div></div></dialog>`;

const DATA = {dims: cgData.dims, b: cgData.buildings.map(c => ({n: c.name, id: c.id, t: c.tier, y: c.type, P: c.P, E: c.E, pub: c.pub, exp: c.exp, pr: c.pubReal ? 1 : 0, er: c.expReal ? 1 : 0}))};

const DIMS = DATA.dims, N = DIMS.length;
const SHORT = ['Aesthetic','Functional','Place','Social','Cultural','Environ.','Economic','Technical','Wellbeing','Context'];
const DCOL = ['#94745A','#F59419','#F76685','#D98DB7','#B92150','#42A9BC','#6C9C60','#084A22','#005F89','#8F71A5'];
const TIERN = {icon:'Landmarks',known:'Well known',everyday:'Everyday places'};
const TYPEG = t => /Park|Nature|Zoo|Playground|Garden/.test(t) ? 'Parks and nature' : /Hawker|Market/.test(t) ? 'Food and markets' : /Museum|Mosque|Temple|Church|Arts|Performing|Monument|Heritage/.test(t) ? 'Culture and heritage' : /housing|Civic|Community|Library/i.test(t) ? 'Housing, civic, community' : /Education|Research|School|Campus|Hospital/i.test(t) ? 'Education, research, health' : /Hotel|Residential|house/i.test(t) ? 'Hotels and homes' : /Retail|Mixed|Airport|Observation|Integrated|Sports|Bridge|Infrastructure|Office|Transport/i.test(t) ? 'Retail, mixed-use, transport' : 'Other';
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const PHOTO = photosData; // id -> {src, credit}
const B = DATA.b.map((b, i) => ({...b, i}));
const S = {side:'both', sort:'sim', view:'grid', sel:null, hov:null, q:''};
const norm = t => t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’']/g, '');
const hit = b => !S.q || norm(b.n).includes(norm(S.q));
const $ = id => document.getElementById(id);
const GRID = '#e4dfd5', INK = '#141414';

const share = (b, k) => k === 'pub' ? b.pub.map(v => b.P ? v / b.P : 0) : k === 'exp' ? b.exp.map(v => b.E ? v / b.E : 0) : b.pub.map((v, i) => ((b.P ? v / b.P : 0) + (b.E ? b.exp[i] / b.E : 0)) / 2);
const has = b => S.side === 'pub' ? b.P > 0 : S.side === 'exp' ? b.E > 0 : b.P > 0 && b.E > 0; // 'both' needs both sides
const vec = b => S.side === 'both' ? [...share(b,'pub'), ...share(b,'exp')] : share(b, S.side);
const unit = v => { const n = Math.hypot(...v) || 1; return v.map(x => x / n); };
const cos = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
const topk = (v, k) => { const f = S.side === 'both' ? v.slice(0, N).map((x, i) => x + v[N + i]) : v; return f.map((x, i) => [x, i]).sort((a, b) => b[0] - a[0]).slice(0, k).map(x => x[1]); };
const top2 = v => topk(v, 2);

function kmeans(U, k) {
  const C = [U[0]];
  while (C.length < k) { let best = 0, bd = -1; U.forEach((u, i) => { const d = Math.min(...C.map(c => 1 - cos(u, c))); if (d > bd) { bd = d; best = i; } }); C.push(U[best]); }
  let lab = [];
  for (let it = 0; it < 30; it++) {
    lab = U.map(u => { let bi = 0, bs = -2; C.forEach((c, j) => { const s = cos(u, c); if (s > bs) { bs = s; bi = j; } }); return bi; });
    C.forEach((c, j) => { const m = U.filter((_, i) => lab[i] === j); if (m.length) C[j] = unit(c.map((_, d) => m.reduce((s, u) => s + u[d], 0))); });
  }
  return {C, lab};
}
function pca(U) {
  const D = U[0].length, mean = Array(D).fill(0); U.forEach(u => u.forEach((x, d) => mean[d] += x / U.length));
  const X = U.map(u => u.map((x, d) => x - mean[d])), comp = [];
  for (let c = 0; c < 2; c++) {
    let v = Array.from({length: D}, (_, d) => Math.sin(d * 1.7 + c * 3.1) + 1.2);
    for (let it = 0; it < 80; it++) {
      const w = Array(D).fill(0); X.forEach(x => { const p = cos(x, v); x.forEach((xi, d) => w[d] += p * xi); });
      comp.forEach(q => { const p = cos(w, q); w.forEach((_, d) => w[d] -= p * q[d]); });
      v = unit(w);
    }
    comp.push(v);
  }
  // xy: each building's position; comp: the two directions; share: how much of the differences each direction shows
  const tot = X.reduce((s, x) => s + cos(x, x), 0) || 1;
  return {xy: X.map(x => [cos(x, comp[0]), cos(x, comp[1])]), comp, share: comp.map(v => X.reduce((s, x) => s + cos(x, v) ** 2, 0) / tot)};
}

// one building's spider chart; scaled to its own largest share so the shape reads
function radar(b, size, opts = {}) {
  const r = size * (opts.labels ? .3 : .42), c = size / 2, out = [];
  const pt = (i, f) => { const a = -Math.PI / 2 + i * 2 * Math.PI / N; return [c + Math.cos(a) * r * f, c + Math.sin(a) * r * f]; };
  out.push(`<svg viewBox="0 0 ${size} ${size}"${opts.cls ? ` class="${opts.cls}"` : ''} role="img" aria-label="${esc(b.n)} spider chart">`);
  [.5, 1].forEach(f => out.push(`<polygon points="${DIMS.map((_, i) => pt(i, f).join(',')).join(' ')}" fill="none" stroke="${GRID}" stroke-width="1"/>`));
  DIMS.forEach((_, i) => { const [x, y] = pt(i, 1); out.push(`<line x1="${c}" y1="${c}" x2="${x}" y2="${y}" stroke="${GRID}" stroke-width="1"/>`); });
  const sides = S.side === 'both' ? ['pub', 'exp'] : [S.side];
  const shs = sides.map(k => share(b, k)), mx = Math.max(.0001, ...shs.flat());
  const ptsOf = (sh, m) => sh.map((v, i) => pt(i, Math.max(.04, v / m)).map(n => n.toFixed(1)).join(',')).join(' ');
  shs.forEach((sh, j) => out.push(`<polygon points="${ptsOf(sh, mx)}" fill="var(--fp-${sides[j]}f)" stroke="var(--fp-${sides[j]})" stroke-width="${opts.labels ? 2 : 1.4}" stroke-linejoin="round"/>`));
  if (opts.over) { const o = opts.over, osh = sides.map(k => share(o, k)), om = Math.max(.0001, ...osh.flat()); osh.forEach(sh => out.push(`<polygon points="${ptsOf(sh, om)}" fill="none" stroke="${INK}" stroke-width="1.6" stroke-dasharray="4 3" stroke-linejoin="round"/>`)); }
  if (opts.labels) DIMS.forEach((_, i) => { const [x, y] = pt(i, 1.2), dx = x - c; out.push(`<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${size * .045}" fill="#55524C" text-anchor="${Math.abs(dx) < 4 ? 'middle' : dx > 0 ? 'start' : 'end'}" dominant-baseline="middle">${SHORT[i]}</text>`); });
  out.push('</svg>');
  return out.join('');
}

let L = [], U = [], KM = null, XY = null, AX = null;
function compute() {
  L = B.filter(has);
  U = L.map(b => unit(vec(b)));
  KM = L.length > 2 ? kmeans(U, Math.max(2, Math.min(8, Math.round(Math.sqrt(L.length / 2))))) : null;
  AX = L.length > 2 ? pca(U) : null; XY = AX && AX.xy;
  if (S.sel && !L.includes(S.sel)) S.sel = null;
}
const simTo = (a, b) => cos(U[L.indexOf(a)], U[L.indexOf(b)]);
const groupName = idxs => idxs.map(i => DIMS[i]).join(' + ');

function groups() {
  if (S.sel) {
    const ranked = L.filter(b => b !== S.sel).map(b => [b, simTo(S.sel, b)]).sort((a, b) => b[1] - a[1]);
    const bands = [['Very alike', .9, 1.01], ['Alike', .75, .9], ['Somewhat alike', .5, .75], ['Different', -1, .5]];
    return [['Selected', '', [[S.sel, 1]]], ...bands.map(([n, lo, hi]) => [n, `${Math.round(Math.max(0, lo) * 100)}${hi > 1 ? '%+' : '–' + Math.round(hi * 100) + '%'} shape match`, ranked.filter(x => x[1] >= lo && x[1] < hi)])].filter(g => g[2].length);
  }
  if (S.sort === 'sim' && KM) {
    const gs = KM.C.map((c, j) => [j, L.map((b, i) => [b, cos(U[i], c), i]).filter(x => KM.lab[x[2]] === j)]).filter(g => g[1].length).sort((a, b) => b[1].length - a[1].length);
    const key = j => topk(KM.C[j], 2).slice().sort().join(), dup = j => gs.filter(g => key(g[0]) === key(j)).length > 1;
    return gs.map(([j, m]) => ['Mostly ' + groupName(topk(KM.C[j], dup(j) ? 3 : 2)), m.length + ' building' + (m.length === 1 ? '' : 's'), m.sort((a, b) => b[1] - a[1]).map(x => [x[0]])]);
  }
  if (S.sort === 'tier') return ['icon', 'known', 'everyday'].map(t => [TIERN[t], '', L.filter(b => b.t === t).map(b => [b])]).filter(g => g[2].length);
  if (S.sort === 'type') { const m = {}; L.forEach(b => (m[TYPEG(b.y)] = m[TYPEG(b.y)] || []).push([b])); return Object.entries(m).sort((a, b) => b[1].length - a[1].length).map(([k, v]) => [k, v.length + ' building' + (v.length === 1 ? '' : 's'), v]); }
  return [['All buildings', '', [...L].sort((a, b) => a.n.localeCompare(b.n)).map(b => [b])]];
}

// Numbers that are not from the real pipelines yet are marked "(sample)", as on the map
const smp = (real, n) => real || !n ? '' : ' (sample)';
const cnt = b => S.side === 'pub' ? `${b.P} comment${b.P === 1 ? '' : 's'}${smp(b.pr, b.P)}` : S.side === 'exp' ? `${b.E} text${b.E === 1 ? '' : 's'}${smp(b.er, b.E)}` : `${b.P} pub · ${b.E} exp${(b.P && !b.pr) || (b.E && !b.er) ? ' (sample)' : ''}`;
function renderGrid() {
  const gs = groups().map(([h, sub, items]) => [h, S.q ? '' : sub, items.filter(([b]) => b === S.sel || hit(b))]).filter(g => g[2].length);
  $('fpOut').innerHTML = !gs.length ? `<p class="fp-empty">No buildings match “${esc(S.q)}”.</p>` : `<div class="fp-grid">${gs.map(([h, sub, items]) => `<div class="fp-gh"><h3>${esc(h)}</h3>${sub ? `<span>${esc(sub)}</span>` : ''}</div>` + items.map(([b, s]) => `<button type="button" class="fp-card${b === S.sel ? ' on' : ''}" data-i="${b.i}" aria-pressed="${b === S.sel}">${radar(b, 120)}<span class="fp-nm">${esc(b.n)}</span><span class="fp-sub">${s !== undefined && S.sel && b !== S.sel ? `<span class="fp-sim">${Math.round(Math.max(0, s) * 100)}%</span> · ` : ''}${cnt(b)}</span></button>`).join('')).join('')}</div>`;
  $('fpOut').querySelectorAll('.fp-card').forEach(el => {
    const b = B[+el.dataset.i];
    el.onclick = () => select(b === S.sel ? null : b);
    el.onmouseenter = () => { if (S.sel && b !== S.sel) { S.hov = b; renderPanel(); } };
    el.onmouseleave = () => { if (S.hov) { S.hov = null; renderPanel(); } };
  });
}

let ro = null;
// Shape map helpers: what each map direction stands for, and the shape groups (same groups and names as "Group by Shape")
const GCOL = ['#0072B2','#E69F00','#009E73','#CC79A7','#56B4E9','#D55E00','#8C7E00','#6E6E6E'];
const axisEnds = v => {
  const w = DIMS.map((_, d) => S.side === 'both' ? v[d] + v[N + d] : v[d]).map((x, d) => [x, d]).sort((p, q) => p[0] - q[0]);
  const nm = arr => arr.length ? arr.map(x => DIMS[x[1]]).join(' & ') : 'other values';
  return {lo: nm(w.slice(0, 2).filter(x => x[0] < 0)), hi: nm(w.slice(-2).reverse().filter(x => x[0] > 0))};
};
const kLive = () => KM ? KM.C.map((_, j) => j).filter(j => KM.lab.includes(j)).sort((p, q) => KM.lab.filter(x => x === q).length - KM.lab.filter(x => x === p).length) : [];
const kName = j => { const key = c => topk(KM.C[c], 2).slice().sort().join(), dup = kLive().filter(c => key(c) === key(j)).length > 1; return 'Mostly ' + groupName(topk(KM.C[j], dup ? 3 : 2)); };
function renderMap() {
  const tops = [...new Set(L.map(b => top2(vec(b))[0]))].sort((a, b) => a - b);
  const live = kLive(), gcol = j => GCOL[live.indexOf(j) % GCOL.length], byGroup = !!KM; // dots are coloured by shape group (most-mentioned value only if there are too few buildings to group)
  const ex = AX ? AX.comp.map(axisEnds) : null, pct = AX ? Math.round((AX.share[0] + AX.share[1]) * 100) : 0;
  const desc = 'This map shows how alike buildings are in what people value about them. Each dot is a building, placed by its mix of values rather than its location, so buildings described in similar ways cluster together. Colours mark the shape groups.';
  const legend = byGroup ? live.map(j => `<span><i style="background:${gcol(j)}"></i>${esc(kName(j))} (${KM.lab.filter(x => x === j).length})</span>`).join('') : tops.map(i => `<span><i style="background:${DCOL[i]}"></i>${DIMS[i]}</span>`).join('');
  $('fpOut').innerHTML = `<div class="fp-maphd"><h3 class="fp-maptitle">Shape map view</h3><p class="fp-mapdesc">${desc}</p></div><div class="fp-mapkey"><span class="lab">${byGroup ? 'Shape groups' : 'Most mentioned value'}</span>${legend}</div><div class="fp-fig" id="fpFig"><svg id="fpMsvg"></svg><div class="fp-tip" id="fpTip" hidden></div></div>`;
  const svg = $('fpMsvg'), fig = $('fpFig');
  const draw = () => {
    if (!XY) { svg.innerHTML = ''; return; }
    const W = fig.clientWidth, H = fig.clientHeight, m = 44;
    const xs = XY.map(p => p[0]), ys = XY.map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const X = x => m + (x - x0) / ((x1 - x0) || 1) * (W - 2 * m), Y = y => m + (y - y0) / ((y1 - y0) || 1) * (H - 2 * m);
    const near = S.sel ? L.filter(b => b !== S.sel).map(b => [b, simTo(S.sel, b)]).sort((a, b) => b[1] - a[1]).slice(0, 5).map(x => x[0]) : [];
    const halo = 'paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round';
    // axes: dashed lines through the average building, labelled at the edges with the values that grow that way
    const axes = !ex ? '' : `<g pointer-events="none" font-size="12.5" fill="#55524C"><line x1="${m / 2}" x2="${W - m / 2}" y1="${Y(0).toFixed(1)}" y2="${Y(0).toFixed(1)}" stroke="#d8d2c6" stroke-dasharray="4 4"/><line y1="${m / 2}" y2="${H - m / 2}" x1="${X(0).toFixed(1)}" x2="${X(0).toFixed(1)}" stroke="#d8d2c6" stroke-dasharray="4 4"/>`
      + `<text x="${m}" y="${H - 14}">← More ${esc(ex[0].lo)}</text><text x="${W - m}" y="${H - 14}" text-anchor="end">More ${esc(ex[0].hi)} →</text>`
      + `<text transform="translate(18 ${m}) rotate(-90)" text-anchor="end">More ${esc(ex[1].lo)} →</text><text transform="translate(18 ${H - m}) rotate(-90)">← More ${esc(ex[1].hi)}</text></g>`;
    const dots = L.map((b, i) => { const sel = b === S.sel, nr = near.includes(b); return `<circle data-k="${i}" cx="${X(XY[i][0]).toFixed(1)}" cy="${Y(XY[i][1]).toFixed(1)}" r="${sel ? 9 : 6}" fill="${byGroup ? gcol(KM.lab[i]) : DCOL[top2(vec(b))[0]]}" fill-opacity="${hit(b) ? .9 : .1}" stroke="${sel ? '#f05628' : nr ? INK : '#fff'}" stroke-opacity="${hit(b) || sel ? 1 : .2}" stroke-width="${sel ? 3 : nr ? 2 : 1}" style="cursor:pointer"/>`; }).join('');
    // group names at the middle of each group's dots (groups of 5+ only, so small groups don't crowd the map; the key lists them all)
    const glabels = !byGroup || S.sel ? '' : live.map(j => { const ix = L.map((_, i) => i).filter(i => KM.lab[i] === j); if (ix.length < 5) return ''; const cx = ix.reduce((s, i) => s + X(XY[i][0]), 0) / ix.length, cy = ix.reduce((s, i) => s + Y(XY[i][1]), 0) / ix.length; return `<text class="fp-gl" x="${cx.toFixed(1)}" y="${(cy - 12).toFixed(1)}" text-anchor="middle" font-size="12.5" font-weight="600" fill="${gcol(j)}" pointer-events="none" style="${halo}">${esc(kName(j).replace('Mostly ', ''))}</text>`; }).join('');
    svg.innerHTML = axes + dots + glabels
      + (S.sel ? `<text x="${(X(XY[L.indexOf(S.sel)][0]) + 12).toFixed(1)}" y="${(Y(XY[L.indexOf(S.sel)][1]) + 4).toFixed(1)}" font-size="14" fill="${INK}" style="${halo}">${esc(S.sel.n)}</text>` : '');
    // keep group names from overlapping: biggest group keeps its spot, each next one moves up or down to the nearest free space
    const placed = [], hits = (a, b) => a.x < b.x + b.w + 6 && b.x < a.x + a.w + 6 && a.y < b.y + b.h + 2 && b.y < a.y + a.h + 2;
    svg.querySelectorAll('text.fp-gl').forEach(t => {
      const bb = t.getBBox(), y0 = +t.getAttribute('y');
      for (const dy of [0, ...Array.from({length: 24}, (_, k) => (k >> 1 ? (k >> 1) + 1 : 1) * 15 * (k % 2 ? 1 : -1))]) {
        const box = {x: Math.max(4, Math.min(W - 4 - bb.width, bb.x)), y: bb.y + dy, w: bb.width, h: bb.height};
        if (box.y < 4 || box.y + box.h > H - 4 || placed.some(p => hits(box, p))) continue;
        t.setAttribute('y', (y0 + dy).toFixed(1)); t.setAttribute('x', (box.x + bb.width / 2).toFixed(1)); placed.push(box); break;
      }
    });
    svg.querySelectorAll('circle').forEach(c => {
      const b = L[+c.dataset.k];
      c.onmouseenter = () => { const t = $('fpTip'); t.innerHTML = `${radar(b, 130)}<div>${esc(b.n)}</div>`; t.hidden = false; const cx = +c.getAttribute('cx'), cy = +c.getAttribute('cy'); t.style.left = Math.min(W - 166, cx + 12) + 'px'; t.style.top = Math.max(4, Math.min(H - 196, cy - 90)) + 'px'; if (S.sel && b !== S.sel) { S.hov = b; renderPanel(); } };
      c.onmouseleave = () => { $('fpTip').hidden = true; if (S.hov) { S.hov = null; renderPanel(); } };
      c.onclick = () => select(b === S.sel ? null : b);
    });
  };
  if (ro) ro.disconnect();
  ro = new ResizeObserver(draw); ro.observe(fig);
}

function renderPanel() {
  const P = $('fpPanel'), sideWord = {pub:'public comments', exp:'award texts', both:'public comments and award texts'}[S.side];
  const hidden = B.filter(b => !has(b)).length;
  const W_PUB = '<span class="fp-w pub">public comments</span>', W_EXP = '<span class="fp-w exp">award texts</span>';
  const sideHTML = {pub: W_PUB, exp: W_EXP, both: `${W_PUB} and ${W_EXP}`}[S.side];
  const keyHTML = S.side === 'both' ? `<div class="fp-key"><span><i style="border-color:var(--fp-pub)"></i>Public</span><span><i style="border-color:var(--fp-exp)"></i>Expert</span></div>` : S.sel ? `<div class="fp-key"><span><i style="border-color:var(--fp-${S.side})"></i>${esc(S.sel.n)}</span><span><i style="border-color:${INK};border-top-style:dashed"></i>${S.hov ? esc(S.hov.n) : 'Closest match'}</span></div>` : '';
  if (S.view === 'map') {
    $('fpHowTag').textContent = 'Shape map'; $('fpHowTag').className = 'fp-vtag map';
    $('fpHowCols').innerHTML = `<p><b>Position.</b> Each dot is a building, placed by the share of its comments or award texts that mention each value. Dots close together have similar value shapes. The centre is the average building, and the edge labels show which values grow in each direction.</p><p><b>Colour.</b> Colours show shape groups, the same groups as Group by Shape in the grid.</p><p><b>Limits.</b> A flat map can't show every difference, so nearby dots aren't always alike. Hover a dot to preview its spider chart, or click it to see its closest matches and exact % match.</p>`;
  } else {
    $('fpHowTag').textContent = {both: 'Both views', pub: 'Public view', exp: 'Expert view'}[S.side];
    $('fpHowTag').className = 'fp-vtag ' + S.side;
    $('fpHowCols').innerHTML = `<p>Each spider chart has 10 spokes, one per value. Every chart is scaled to its own largest value, so you're comparing shapes, not amounts.</p><p>The further out a point, the larger the share of ${sideHTML} that mention that value.</p>`;
  }
  $('fpMain').classList.toggle('nosel', !S.sel);
  if (!S.sel) { P.classList.remove('sel'); P.innerHTML = ''; return; }
  const b = S.sel, ranked = L.filter(x => x !== b).map(x => [x, simTo(b, x)]).sort((p, q) => q[1] - p[1]);
  const over = S.hov || (ranked[0] && ranked[0][0]);
  const lead = top2(vec(b)).map(i => `<span class="fp-lv" style="--c:${DCOL[i]}"><i></i>${DIMS[i]}</span>`).join(' and ');
  const hint = S.side === 'both' ? '' : `<p class="fp-ohint"><svg width="22" height="8" viewBox="0 0 22 8" aria-hidden="true"><path d="M1 4h20" stroke="currentColor" stroke-width="1.8" stroke-dasharray="4 3"/></svg>Hover any chart in the grid to overlay it here.</p>`;
  const ph = b.id && PHOTO[b.id], photo = ph && ph.src ? `<figure class="fp-photo"><img src="${esc(ph.src)}" alt="${esc(b.n)}" loading="lazy">${ph.credit ? `<figcaption>${esc(ph.credit)}</figcaption>` : ''}</figure>` : '';
  const chips = arr => arr.map(([x, s]) => `<button type="button" class="fp-chip" data-i="${x.i}">${esc(x.n)} <span>${Math.round(Math.max(0, s) * 100)}%</span></button>`).join('');
  P.classList.add('sel');
  P.innerHTML = `<button type="button" class="fp-x" id="fpX" aria-label="Close ${esc(b.n)}" title="Close"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3L5 8l5 5" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></button><h2>${esc(b.n)}</h2>${photo}${radar(b, 300, {labels: true, cls: 'fp-big', over: S.side === 'both' ? null : over})}${keyHTML}<p class="fp-led2">Led by ${lead}</p>${hint}${b.id ? `<a class="fp-dlink fp-plink fp-plink-top" href="#sentiment-${b.id}">Explore full sentiment analysis <span aria-hidden="true">→</span></a>` : ''}<div class="fp-lst"><b>Most alike</b>${chips(ranked.slice(0, 4))}</div><div class="fp-lst"><b>Most different</b>${chips(ranked.slice(-3).reverse())}</div><div class="fp-pfoot"><div class="fp-meta">${esc(TIERN[b.t])} · ${esc(b.y)} · ${cnt(b)}</div></div>`;
  P.querySelectorAll('.fp-chip').forEach(el => el.onclick = () => select(B[+el.dataset.i]));
  $('fpX').onclick = () => select(null);
}

function select(b) { S.sel = b; S.hov = null; if (b && S.q) { S.q = ''; $('fpQ').value = ''; } render(); if (b && S.view === 'grid' && matchMedia('(max-width:900px)').matches) $('fpPanel').scrollIntoView({behavior: 'smooth', block: 'start'}); }
function render() {
  [['fpSide', 'side'], ['fpSort', 'sort']].forEach(([id, k]) => $(id).querySelectorAll('button').forEach(el => el.setAttribute('aria-pressed', String(el.dataset.v === S[k] && !(k === 'sort' && S.view === 'map')))));
  $('fpMapTg').setAttribute('aria-pressed', String(S.view === 'map'));
  $('fpView').classList.toggle('is-map', S.view === 'map');
  $('fpLegend').hidden = S.view === 'map';
  $('fpLegend').querySelectorAll('[data-k]').forEach(el => { el.hidden = S.side !== 'both' && el.dataset.k !== S.side; });
  const lockSort = S.view === 'map' || !!S.sel;
  $('fpSort').querySelectorAll('button').forEach(el => { el.disabled = lockSort; });
  $('fpSortG').classList.toggle('off', lockSort);
  $('fpSortG').title = S.view === 'map' ? 'Grouping applies to the grid only' : S.sel ? 'Clear the selection to group again' : '';
  const m = S.q ? L.filter(hit).length : 0;
  $('fpCount').textContent = S.q ? `${m} of ${L.length} match` : `${L.length} of ${B.length} buildings shown`;
  renderPanel();
  if (S.view === 'grid') { if (ro) { ro.disconnect(); ro = null; } renderGrid(); } else renderMap();
}

// mount into the CommonGround page and its hash routing
let mounted = false, built = false;
function build() {
  if (built) return; built = true;
  [['fpSide', 'side'], ['fpSort', 'sort']].forEach(([id, k]) => $(id).querySelectorAll('button').forEach(el => el.onclick = () => { S[k] = el.dataset.v; if (k === 'side') compute(); render(); }));
  $('fpMapTg').onclick = () => { S.view = S.view === 'map' ? 'grid' : 'map'; render(); };
  const DDESC = ["How form, proportion, materials and façade give a building a clear and memorable identity.", "How well layout, circulation and access serve the people using it, and adapt as needs change.", "How a place fosters belonging, identity and emotional wellbeing.", "Spaces that invite people to meet, gather and feel they belong, across ages and abilities.", "How a building carries heritage, symbolism and local traditions forward.", "Greenery, natural ventilation and energy efficiency that respond to the tropical climate.", "Long-term value through durability, sensible upkeep and the activity it attracts.", "The quality of structure, construction, craftsmanship and detailing.", "Comfort, safety, daylight and spaces that let people rest and recover.", "How a building responds to its site, its neighbours and its surroundings."];
  const pill = i => `<span role="listitem" class="fp-pill2" style="--c:${DCOL[i]}" title="${esc(DDESC[i])}"><i aria-hidden="true"></i>${esc(DIMS[i])}</span>`;
  $('fpDims').innerHTML = [[0, 1, 4, 3], [2, 5, 6], [7, 8, 9]].map(r => `<div class="fp-prow">${r.map(pill).join('')}</div>`).join('');
  let anchor = null, openD = null;
  const place = () => {
    if (!openD || !anchor) return;
    const r = anchor.getBoundingClientRect(), vw = document.documentElement.clientWidth, vh = window.innerHeight;
    const w = Math.min(openD.offsetWidth || 400, vw - 24);
    const left = Math.max(12, Math.min(vw - 12 - w, r.right - w));
    let top = r.bottom + 14;
    openD.style.left = left + 'px'; openD.style.top = top + 'px';
    openD.style.setProperty('--ax', Math.max(18, Math.min(w - 18, r.left + r.width / 2 - left)) + 'px');
    openD.querySelector('.fp-dlg-in').style.maxHeight = Math.max(200, vh - top - 16) + 'px';
  };
  const openDlg = (d, btn) => { anchor = btn; openD = d; if (d.showModal) d.showModal(); else d.setAttribute('open', ''); place(); btn.setAttribute('aria-expanded', 'true'); };
  window.addEventListener('resize', place); window.addEventListener('scroll', place, {passive: true});
  const shutDlg = d => { if (d.close) d.close(); else d.removeAttribute('open'); };
  ['fpHowDlg', 'fpDimDlg'].forEach(id => $(id).addEventListener('close', () => { if (anchor) anchor.setAttribute('aria-expanded', 'false'); openD = null; }));
  ['fpHowDlg', 'fpDimDlg'].forEach(id => { const d = $(id); d.querySelector('[data-close]').onclick = () => shutDlg(d); d.addEventListener('click', e => { if (e.target === d) shutDlg(d); }); });
  $('fpHowBtn').onclick = () => openDlg($('fpHowDlg'), $('fpHowBtn'));
  $('fpDimBtn').onclick = () => openDlg($('fpDimDlg'), $('fpDimBtn'));
  $('fpDimMore').onclick = () => shutDlg($('fpDimDlg'));
  const q = $('fpQ');
  q.oninput = () => { S.q = q.value.trim(); render(); };
  q.onkeydown = e => {
    if (e.key === 'Enter') { const f = L.filter(hit).sort((a, b) => norm(a.n).indexOf(norm(S.q)) - norm(b.n).indexOf(norm(S.q)) || a.n.localeCompare(b.n))[0]; if (f) { e.preventDefault(); select(f); } }
    if (e.key === 'Escape' && q.value) { e.stopPropagation(); q.value = ''; S.q = ''; render(); }
  };
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && S.sel && !$('fpView').hidden) select(null); });
  compute(); render();
}
function route() {
  const on = location.hash === '#value-shapes', v = $('fpView'), a = $('navFp');
  if (!v) return;
  v.hidden = !on;
  a.toggleAttribute('aria-current', on); if (on) a.setAttribute('aria-current', 'page');
  if (!on) return;
  ['homeView', 'sentimentView', 'awardsView'].forEach(id => { const el = $(id); if (el) el.hidden = true; });
  ['navMap', 'navAw'].forEach(id => { const el = $(id); if (el) el.removeAttribute('aria-current'); });
  build(); window.scrollTo(0, 0);
}
function mount() {
  if (mounted) return true;
  const nav = document.querySelector('header.mast nav'), aw = $('awardsView');
  if (!nav || !aw || !$('navAw')) return false;
  mounted = true;
  const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
  const a = document.createElement('a'); a.href = '#value-shapes'; a.id = 'navFp'; a.textContent = 'Value shapes'; nav.insertBefore(a, $('navAw'));
  const sec = document.createElement('section'); sec.className = 'wrap'; sec.id = 'fpView'; sec.hidden = true; sec.setAttribute('aria-labelledby', 'fpH'); sec.innerHTML = MARKUP; sec.querySelector('h1').id = 'fpH';
  aw.after(sec);
  // let the page's own router run first, then take over for #value-shapes
  window.addEventListener('hashchange', () => setTimeout(route, 0));
  setTimeout(route, 0);
  return true;
}
if (!mount()) { const mo = new MutationObserver(() => { if (mount()) mo.disconnect(); }); mo.observe(document.documentElement, {childList: true, subtree: true}); }
})();
