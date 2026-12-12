"""Rehearse packaged transfer apps with a local command registry and in-memory services.

Run with an unpacked viewer, runtime command-registry.mjs, private evidence
directory, renderer (gpu or soft), and viewport width. No real accounts are used.
"""

import hashlib
import json
import mimetypes
import re
import sys
import traceback
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import expect, sync_playwright

site, registry_path, evidence = map(Path, sys.argv[1:4])
mode, width = sys.argv[4], int(sys.argv[5])
if mode not in ("gpu", "soft") or not __debug__:
    raise ValueError("Choose gpu or soft and run with assertions enabled")
dest = evidence / f"packaged-{mode}-{width}"
dest.mkdir(parents=True, exist_ok=True)
failures = []


def btn(z, s):
    return z.get_by_role("button", name=s, exact=True)


def renderer(page):
    return page.evaluate(
        """()=>{const gl=document.createElement('canvas').getContext('webgl2');return gl?.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}"""
    )


def open_browser(pw, mode):
    args = (
        ["--enable-gpu", "--ignore-gpu-blocklist", "--use-gl=angle", "--use-angle=gl"]
        if mode == "gpu"
        else [
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
        ]
    )
    return pw.chromium.launch(
        channel="chromium",
        headless=True,
        args=args + ["--disable-background-networking", "--disable-component-update"],
    )


def app(b, n):
    p = b.new_page(
        viewport={"width": width, "height": 840},
        has_touch=width < 750,
        service_workers="block",
    )
    p.set_default_timeout(5400)
    r = next(
        r
        for r in json.loads((site / "assets/desktop/apps.json").read_bytes())["apps"]
        if r["id"] == n
    )
    base = site / Path(r["path"]).parent

    def route(res):
        url = urlsplit(res.request.url)
        key = url.path.strip("/")
        if url.hostname != "isolated.invalid" or res.request.method != "GET":
            failures.append("Unexpected external request")
            return res.abort()
        if not key:
            return res.fulfill(
                content_type="text/html",
                body='<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0;font:14px system-ui}.window-content{height:calc(100dvh - 48px);overflow:auto;box-sizing:border-box}</style>',
            )
        if key == "command-registry.mjs":
            return res.fulfill(path=registry_path, content_type="text/javascript")
        if key not in r["files"]:
            failures.append("Missing package file " + key)
            return res.abort()
        data = (base / key).read_bytes()
        assert hashlib.sha256(data).hexdigest() == r["files"][key]["sha256"]
        return res.fulfill(
            body=data,
            content_type=mimetypes.guess_type(key)[0] or "application/octet-stream",
        )

    p.route("**/*", route)
    p.on("pageerror", lambda e: failures.append(str(e)))
    p.on("console", lambda e: failures.append(e.text) if e.type == "error" else None)
    p.goto("https://isolated.invalid/")
    p.evaluate("name=>document.title=name", n)
    gpu = renderer(p)
    print(n, gpu)
    assert gpu and (
        "SwiftShader" in gpu
        if mode == "soft"
        else any(device in gpu for device in ("Intel", "NVIDIA", "AMD", "Radeon"))
        and not any(
            name in gpu.lower() for name in ("swiftshader", "llvmpipe", "software")
        )
    )
    return p


host = """const session={public:{sub:'qa',sid:'user',kind:'registered',name:'Demo'}};
const context={valid:()=>true,owner:'qa',files};
const host={w:{id:1},session:()=>session,storage:{workspaceFileContext:async()=>context,accountFileContext:async()=>context,workspaceOwner:()=>'qa',signedInSubject:()=>'qa'},desktop:{updateAccountFileBinding:()=>{}},ui:{confirm:async()=>false,prompt:async()=>window.testTitle}};
const abort=new AbortController();host.signal=abort.signal;host.desktop.windows=[host.w];
window.account='qa';window.current=session;window.closedWindow=false;
const {createCommandRegistry}=await import('/command-registry.mjs');
const registry=createCommandRegistry({currentSubject:()=>window.account,currentSession:()=>window.current});
window.registry=registry;
host.commands=registry.scope({windowId:'1',appId:document.title,owner:'qa',isOpen:()=>!window.closedWindow});
window.run=(command,args)=>registry.execute({windowId:'1',command,args});
window.end=()=>{abort.abort();view.dispose();view.element.remove()};
const {mount}=await import('/index.mjs');window.view=mount(host);document.body.append(view.element)"""


def cmd(p, op, args):
    return p.evaluate("([op,args])=>run(op,args)", [op, args])


def rejects(p, op, args):
    result = p.evaluate(
        "async ([op,args])=>{try{await run(op,args);return false}catch(e){return e.message}}",
        [op, args],
    )
    assert result, (op, args)
    return result


def files(p):
    p.evaluate(
        """async()=>{window.calls=[];const hash='a'.repeat(64);let moved=false;
 const files={check(){},list:async()=>({entries:moved?[]:[{name:'note.txt',directory:false,sha256:hash}]}),
 version:async()=>({sha256:hash,acceptedRevision:'128fcf26-7ce5-427c-a333-4708b96c9e00.1'}),
 rename:async(...args)=>{calls.push(['rename',args]);moved=true}};
 """
        + host
        + ";await view.ready}"
    )
    p.wait_for_function("registry.list().length===2")
    data = cmd(p, "inspect-folder", {"query": "NOTE"})
    assert data["entries"] == [
        {"name": "note.txt", "path": "note.txt", "directory": False}
    ]
    args = {"path": "note.txt", "revision": data["revision"]}
    rejects(p, "review-move", {**args, "destination": "elsewhere.txt"})
    rejects(p, "review-move", {**args, "revision": data["revision"] - 1})
    start = "args=>{window.result=run('review-move',args)}"
    p.evaluate(start, args)
    dialog = p.locator("dialog.webos-files-dialog")
    expect(dialog).to_contain_text("An app command requested")
    btn(dialog, "Cancel").click()
    assert not p.evaluate("result").get("committed") and not p.evaluate("calls.length")
    rejects(p, "review-move", args)
    args["revision"] = cmd(p, "inspect-folder", {})["revision"]
    p.evaluate(start, args)
    dialog.get_by_role("textbox").fill("Folder/note.txt")
    p.screenshot(path=dest / "request.png")
    assert p.evaluate("calls.length") == 0
    btn(dialog, "Move").click()
    assert p.evaluate("result")["committed"]
    assert p.evaluate("calls") == [
        [
            "rename",
            [
                "note.txt",
                "Folder/note.txt",
                "a" * 64,
                {"previousRevision": "128fcf26-7ce5-427c-a333-4708b96c9e00.1"},
            ],
        ]
    ]


def ledger(p):
    request = """ const request=async(op,params)=>{window.calls.push([op,params]);if(op==='statement')return {organizationWallets:true,available:18000,held:0,trial:0,transferable:18000,entries:[],nextBefore:null};
if(op==='party-statement')return {business:params.business,owner:'North Co',canPay:true,mandates:[],transferFee:'10000',available:18000,held:0,trial:0,transferable:18000,entries:[],nextBefore:null};
return {'party-wallets':{transfers:true,wallets:[{name:'Example Co',business:'a1111111-2222-4333-8444-555500234123'},{name:'North Co',business:'a1111111-2222-4333-8444-555500234124'}]},'party-recipient':{subject:'party:a1111111-2222-4333-8444-555500234123'},'party-quote':{sender:'example',senderName:'Demo',signer:'Alice',recipientName:'Example Co',recipient:'party:a1111111-2222-4333-8444-555500234123',fee:'10000',available:'18000',totalDebit:'10042',amount:'42',purpose:'Books'},'party-pay':{status:'posted',reference:params?.reference}}[op]};"""
    p.evaluate(
        "async()=>{window.calls=[];" + request + ";const files={request};" + host + "}"
    )

    def click(x):
        btn(p, x).click()

    click("Organization wallets")
    click("Pay an organization from my wallet")
    found = cmd(p, "find-organizations", {"query": "exam"})
    assert found == {
        "total": 1,
        "wallets": [
            {
                "name": "Example Co",
                "reference": "party:a1111111-2222-4333-8444-555500234123",
            }
        ],
    }
    rejects(p, "find-organizations", {"query": "exam", "pay": True})
    search = p.get_by_label("Find an organization in my wallets")
    lookup = p.get_by_label("Recipient organization reference")
    search.fill("exam")
    click("Example Co · 00234123")
    expect(lookup).to_have_value(re.compile("party:a111.*"))
    search.fill("different")
    expect(lookup).to_have_value("")
    search.fill("234123")
    click("Example Co · 00234123")
    p.get_by_label("Principal in regular CC").fill("42")
    p.get_by_label("Shared payment purpose").fill("Books")
    p.screenshot(path=dest / "recipients.png")
    click("Review wallet payment")
    expect(p.get_by_text("10,042 CC", exact=True)).to_be_visible()
    p.screenshot(path=dest / "quote.png")
    click("Edit wallet payment")
    assert "party-pay" not in p.evaluate("calls.map(x=>x[0])")
    lookup.fill("a1111111-2222-4333-8444-555500234123")
    click("Review wallet payment")
    click("Confirm wallet payment")
    expect(p.get_by_text("Payment posted.", exact=False)).to_be_visible()
    paid = p.evaluate("calls.filter(x=>x[0]==='party-pay')")
    assert (
        len(paid) == 1
        and paid[0][1]["fee"] == "10000"
        and paid[0][1]["resource"] == "ledger"
    )
    click("Organization wallets")
    click("Open North Co")
    click("Pay from organization wallet")
    kind = p.get_by_label("Recipient type").filter(visible=True)
    kind.select_option("organization")
    expect(btn(p, "North Co · 00234124")).to_have_count(0)
    click("Example Co · 00234123")
    kind.select_option("person")
    expect(
        p.get_by_role("textbox", name="Recipient username", exact=True)
    ).to_have_value("")


def inventory(p):
    body = """ const order={id:'t1',reference:'Order 7',origin:'East',destination:'West',owner:'Grocer',workers:{sender:'Ann',carrier:'Bo',receiver:'Cal'},revisions:{},roles:['sender','carrier','receiver'],lines:[{name:'Pear',sku:'P1',quantity:3,unit:'each'}]};
 const files={request:async(op,args)=>{window.calls.push([op,args]);
 if (op==='project-save') {
  if (window.saved && args.expectedRevision!==window.saved.acceptedRevision)throw Error('Wrong revision');
  const bytes=Uint8Array.from(atob(args.data),c=>c.charCodeAt(0));
  const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  const sha256=Array.from(hash,x=>x.toString(16).padStart(2,'0')).join('');
  return window.saved={id:args.project,title:args.title,sha256,bytes:bytes.length,data:args.data,
   acceptedRevision:args.project+'.'+(window.saved?Number(window.saved.acceptedRevision.split('.').at(-1))+1:1)};
 }
 if(op==='project-list' && args.resource==='inventory')return {projects:[window.saved],next:null};
 if(op==='project-open') {
  if(args.project!==window.saved.id || (args.expectedRevision!==null && args.expectedRevision!==window.saved.acceptedRevision))throw Error('Wrong project or revision');
  return {...window.saved,...(window.badRead?{sha256:'0'.repeat(64)}:{})};
 }
 if(op==='team-list')return {businesses:[],projects:[]};const r={'branch-transfer-list':{businesses:[{name:'Shop',id:'shop'}],transfers:[{...order,state:'planned'}, {...order,origin:'North',destination:'South',reference:'Order 5',id:'t2',state:'en_route'}]},
 'branch-transfer-options':{locations:[{id:'e',name:'East'},{id:'w',name:'West'}],workers:[{id:'1',name:'Ann'},{id:'2',name:'Bo',fleet:true},{id:'3',name:'Cal'}],products:[{id:'p',name:'Pear',sku:'P1',unit:'each',stock:{e:4,w:0}}]},
 'branch-transfer-plan':{...order,state:'planned'},'branch-transfer-dispatch':{...order,state:'dispatched'},
 'project-list':{projects:[{title:'Delivery',id:'fleet',acceptedRevision:'f1'}]},
 'branch-transfer-fleet':{...order,state:args.phase=='departed'?'en_route':'at_destination'},'branch-transfer-receive':{...order,state:'received'}};
 if(!r[op])throw Error('unexpected call');return r[op]}};
"""
    p.evaluate(
        "async()=>{window.calls=[];"
        + body
        + ";window.mountStockroom=async()=>{"
        + host
        + "};await window.mountStockroom()}"
    )

    def click(x):
        btn(p, x).click()

    btn(p, "Branch transfers").wait_for(timeout=12500)
    if width < 750:
        btn(p, "More tools").wait_for()
        assert p.locator(".binary-studio-tools").bounding_box()["height"] <= 110
        expect(btn(p, "Import")).to_be_hidden()
        btn(p, "More tools").tap()
        picker = p.get_by_role("dialog", name="Inventory tools")
        find = picker.get_by_role("searchbox")
        expect(find).to_be_focused()
        find.fill("not a match")
        expect(picker).to_contain_text("No matching tools")
        find.fill("quality")
        expect(btn(picker, "Quality and recalls")).to_be_visible()
        p.screenshot(path=dest / "tools.png")
        p.keyboard.press("Escape")
        if picker.is_visible():
            p.keyboard.press("Escape")
        expect(picker).to_be_hidden()
        p.set_viewport_size({"width": 1100, "height": 840})
        expect(btn(p, "Import")).to_be_visible()
        expect(btn(p, "More tools")).to_have_count(0)
        p.set_viewport_size({"width": width, "height": 840})
        expect(btn(p, "More tools")).to_be_visible()
        btn(p, "More tools").tap()
        find.fill("Team projects")
        btn(picker, "Team projects").tap()
        expect(picker).to_be_hidden()
        team = p.locator("dialog[open]")
        expect(team).to_contain_text("Team projects")
        btn(team, "Close").click()
    else:
        expect(btn(p, "Import")).to_be_visible()
        expect(btn(p, "More tools")).to_have_count(0)
    p.screenshot(path=dest / "stockroom.png")
    btn(p, "Branch transfers").click(timeout=12500)
    found = cmd(p, "find-transfers", {"query": "WEST grocer"})
    assert found == {
        "total": 1,
        "transfers": [
            {
                "reference": "Order 7",
                "origin": "East",
                "destination": "West",
                "owner": "Grocer",
                "status": "Ready to dispatch",
            }
        ],
    }
    rejects(p, "find-transfers", {"query": "west", "owner": "someone"})
    search = p.get_by_label("Find a transfer")
    expect(p.locator("article:visible")).to_have_count(2)
    search.fill("west GROCER")
    expect(p.locator("article:visible")).to_have_count(1)
    p.screenshot(path=dest / "filtered.png")
    search.fill("no match")
    expect(p.locator("article:visible")).to_have_count(0)
    search.fill("in transit")
    expect(p.locator("article:visible")).to_contain_text("Order 5")
    search.fill("")
    expect(p.locator("article:visible")).to_have_count(2)
    click("Plan a branch transfer")
    expect(p.get_by_role("dialog")).to_contain_text("Open and save")
    assert not p.evaluate('calls.some(([op])=>op==="branch-transfer-plan")')
    click("Close")
    native = p.frame_locator("iframe.binary-studio-native").frame_locator("iframe")

    def add(name):
        native.get_by_role("button", name="Add location", exact=True).first.click()
        inp = native.locator("#loc-name")
        inp.fill("  ")
        native.locator("form:has(#loc-name) button[type=submit]").click()
        expect(native.locator("#loc-name-error")).to_be_visible()
        inp.fill(name)
        native.locator("form:has(#loc-name) button[type=submit]").click()
        expect(inp).to_have_count(0)

    add("Orchard")
    p.evaluate("window.testTitle=null")
    click("Save")
    expect(btn(p, "Save")).to_be_enabled()
    assert not p.evaluate("calls.some(([op])=>op==='project-save')")
    p.evaluate("window.testTitle='Market demo'")
    click("Save")
    status = p.locator(".binary-studio-status")
    expect(status).to_contain_text("Saved Market demo")
    add("Warehouse")
    click("Save")
    p.wait_for_function("window.saved?.acceptedRevision.endsWith('.2')")
    expect(status).to_contain_text("Saved Market demo")
    p.evaluate("async()=>{window.end();await window.mountStockroom()}")
    expect(btn(p, "Open")).to_be_enabled()
    p.evaluate("window.badRead=true")
    click("Open")
    click("Market demo")
    expect(status).to_contain_text("did not match")
    p.evaluate("window.badRead=false")
    click("Open")
    click("Market demo")
    expect(status).to_contain_text("Opened Market demo")
    expect(native.get_by_text("Warehouse", exact=True).first).to_be_visible()
    expect(native.get_by_text("Orchard", exact=True).first).to_be_visible()
    p.screenshot(path=dest / "reopened.png")
    click("Branch transfers")
    click("Plan a branch transfer")
    click("Choose business")
    expect(p.get_by_role("dialog")).to_contain_text("Plan the dispatch")
    click("Close")

    # Move actual stock in the native editor. The browser fixture only fakes Files storage.
    def activate(item):
        if width < 750:
            item.tap()
        else:
            item.click()

    def products():
        activate(native.get_by_text("Products", exact=True).filter(visible=True).first)

    def open_pear():
        activate(native.locator(
            'button.card-hit[aria-label^="Summer pear"], a.cell-link:has-text("Summer pear")'
        ).filter(visible=True).first)

    products()
    activate(native.get_by_role("button", name="Add product", exact=True).first)
    native.get_by_placeholder("e.g. Wireless Mouse M310").fill("Summer pear")
    native.get_by_placeholder("e.g. WM-M310").fill("P1")
    native.get_by_label("Opening stock").first.fill("12")
    native.get_by_role("combobox", name="Location", exact=True).select_option(label="Orchard")
    activate(native.locator("form").filter(has=native.get_by_placeholder(
        "e.g. Wireless Mouse M310")).locator("button[type=submit]").last)
    open_pear()
    activate(native.get_by_role("button", name="Move stock out of Orchard", exact=True))
    native.get_by_role("combobox", name="To", exact=True).select_option(label="Warehouse")
    qty = native.locator("#stock-qty")
    submit = native.locator("form:has(#stock-qty) button[type=submit]")
    qty.fill("0")
    expect(submit).to_be_disabled()
    qty.fill("5")
    expect(native.get_by_text("Moving 5 units from Orchard to Warehouse.", exact=False)).to_be_visible()
    p.screenshot(path=dest / "move-preview.png")
    activate(submit)
    expect(qty).not_to_be_visible()
    click("Save")
    p.wait_for_function("window.saved?.acceptedRevision.endsWith('.3')")
    expect(status).to_contain_text("Saved Market demo")
    p.evaluate("async()=>{window.end();await window.mountStockroom()}")
    click("Open")
    click("Market demo")
    expect(status).to_contain_text("Opened Market demo")
    products()
    open_pear()
    for place, count in [("Orchard", 7), ("Warehouse", 5)]:
        row = native.locator(".item-row.row-stacks").filter(has_text=place)
        expect(row.locator(".product-qty")).to_have_text(f"{count} units")
    expect(native.get_by_text("Moved 5 units from Orchard to Warehouse", exact=True)).to_be_visible()
    p.screenshot(path=dest / "moved.png")


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = open_browser(pw, mode)
        failed = []
        for func in (files, ledger, inventory):
            failures.clear()
            p = app(b, func.__name__)
            try:
                func(p)
                names = p.evaluate("registry.list().map(c=>c.id)")
                assert names
                p.evaluate("window.account='other'")
                assert p.evaluate("registry.list().length") == 0
                assert "unavailable" in rejects(p, names[0], {"query": "test"})
                p.evaluate("window.account='qa';window.closedWindow=true")
                assert "unavailable" in rejects(p, names[0], {"query": "test"})
                p.evaluate("window.closedWindow=false;window.end()")
                assert not p.evaluate("registry.list().length")
                result = p.evaluate("calls.map(([op,args])=>op)")
                assert not failures, failures
                print("PASS", func.__name__, result)
                (dest / (func.__name__ + ".json")).write_text(
                    json.dumps(
                        {
                            "ops": result,
                            "commands": names,
                            "scopeChecks": True,
                            "renderer": renderer(p),
                            "browser": b.version,
                        }
                    )
                )
            except (
                AssertionError,
                PlaywrightError,
                ValueError,
                OSError,
                RuntimeError,
                KeyError,
            ):
                failed.append(func.__name__)
                traceback.print_exc(limit=3)
                print(p.locator("body").inner_text()[-160:])
                p.screenshot(path=dest / (func.__name__ + "-error.png"))
            finally:
                p.close()
        b.close()
        assert not failed, failed
