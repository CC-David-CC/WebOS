"""Offline Chromium regression. AUDIO_VIEWER points to the assembled viewer.

All requests are fulfilled locally. AUDIO_OVERLAY optionally points to candidate
files at the same relative paths. The guest tree belongs to this page only.
"""
import base64
import io
import math
import os
from pathlib import Path
import struct
from urllib.parse import unquote, urlsplit
import wave

from playwright.sync_api import expect, sync_playwright


ORIGIN = 'https://audio.invalid'
ROOTS = [Path(os.environ[key]).resolve() for key in ('AUDIO_OVERLAY', 'AUDIO_VIEWER')
         if key in os.environ]


def serve(route):
    url = route.request.url
    if not url.startswith(ORIGIN + '/') or route.request.method != 'GET':
        return route.abort()
    name = unquote(urlsplit(url).path).lstrip('/') or 'index.html'
    if name == 'config.json':
        return route.fulfill(json={
            'identity': {'mode': 'server', 'issuer': ORIGIN, 'authorityKeys': [], 'apiBase': '/api/v1'},
            'accounts': {'actions': ['register', 'signin']}})
    for root in ROOTS:
        candidate = (root / name).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            options = {'content_type': 'text/javascript'} if name.endswith('.mjs') else {}
            return route.fulfill(path=candidate, **options)
    return route.abort()


def tone(hz):
    sink = io.BytesIO()
    with wave.open(sink, 'wb') as out:
        out.setparams((1, 2, 44100, 44100, 'NONE', ''))
        out.writeframes(b''.join(struct.pack('<h', round(21000 * math.sin(2*math.pi*hz*i/44100)))
                                 for i in range(44100)))
    return sink.getvalue()


def exercise(page):
    page.set_default_timeout(16000)
    page.goto(ORIGIN + '/')
    page.locator('button[title^="files:"]').click()
    originals = {'tone.wav': tone(440), 'other.wav': tone(550)}

    def button(label):
        return page.get_by_role('button', name=label, exact=True).last

    with page.expect_file_chooser() as chooser:
        button('Upload').click()
    chooser.value.set_files([dict(name=n, mimeType='audio/wav', buffer=data)
                             for n, data in originals.items()])
    page.get_by_text('tone.wav', exact=True).first.click()
    button('Open').click()
    frame = page.frame_locator('.audio-editor-frame')
    editor = page.locator('.audio-editor')
    caption = page.locator('.caption-text').last

    def action(name):
        frame.get_by_text('File', exact=True).first.click()
        frame.get_by_text(name, exact=True).first.click()

    def choose(name):
        button('Choose file ' + name).click()
        expect(editor).to_contain_text('44100 Hz')
        expect(caption).to_contain_text(name + ' —')

    def save_as(name):
        action('Save WAV as…')
        page.locator('input:visible').last.fill(name)
        button('Save').click()

    def saved(path):
        expect(editor).to_contain_text('Download before ending this session. /' + path)
        expect(caption).to_contain_text(path.split('/')[-1] + ' —')

    def read(path):
        encoded = page.evaluate("""async path=>{
            const {files}=await workspaceMirrorContext();
            const {data}=await files.read('/'+path);
            let binary='';
            for(let i=0;i<data.length;i+=8192)binary+=String.fromCharCode(...data.subarray(i,i+8192));
            return btoa(binary);
        }""", path)
        return base64.b64decode(encoded)

    def check_pcm(path, source, width):
        with wave.open(io.BytesIO(read(path))) as result:
            assert result.getparams()[:4] == (1, width, 44100, 44100)
            raw = result.readframes(44100)
        samples = struct.unpack('<44100h', originals[source][44:])
        for i, sample in enumerate(samples):
            actual = int.from_bytes(raw[i*width:(i+1)*width], 'little', signed=True)
            assert abs(actual / 256**(width-2) - sample) <= 1

    expect(editor).to_contain_text('44100 Hz')
    expect(caption).to_contain_text('tone.wav —')
    frame.locator('button.pk_play').click()
    page.wait_for_function("document.querySelector('.audio-editor-frame').contentWindow.codiAudio.engine.wavesurfer.isPlaying()")
    page.wait_for_function("!document.querySelector('.audio-editor-frame').contentWindow.codiAudio.engine.wavesurfer.isPlaying()")
    save_as('sample.wav')
    saved('sample.wav')
    check_pcm('sample.wav', 'tone.wav', 2)
    action('Open from temporary files')
    choose('other.wav')
    action('Save WAV')
    saved('other.edited.wav')
    check_pcm('other.edited.wav', 'other.wav', 2)
    assert all(read(name) == data for name, data in originals.items())

    # Hold actual decode and encoder dispatch at deterministic await boundaries.
    page.evaluate("""async()=>{
        const {files}=await workspaceMirrorContext();
        window.replaceEntry=async path=>{
            const old=await files.read(path);
            await files.remove(path,old.version);
            const copy=await files.write(path,old.data,null);
            if(copy.version!==old.version||copy.acceptedRevision===old.acceptedRevision)throw Error('replacement');
            return copy.acceptedRevision;
        };
        const proto=OfflineAudioContext.prototype, decode=proto.decodeAudioData;
        proto.decodeAudioData=async function(...args){
            proto.decodeAudioData=decode;
            const value=await decode.apply(this,args);
            await new Promise(resolve=>window.resumeDecode=resolve);
            return value;
        };
    }""")
    action('Open from temporary files')
    button('Choose file tone.wav').click()
    page.wait_for_function('!!window.resumeDecode')
    page.evaluate("async()=>{await replaceEntry('/tone.wav');resumeDecode()}")
    expect(editor).to_contain_text('audio file changed')
    expect(caption).to_contain_text('other.edited.wav —')
    page.evaluate("""()=>{
        const send=Worker.prototype.postMessage;
        Worker.prototype.postMessage=function(...args){
            if(args[0]?.type!=='start')return send.apply(this,args);
            Worker.prototype.postMessage=send;
            window.resumeWrite=()=>send.apply(this,args);
        };
    }""")
    action('Save WAV')
    page.wait_for_function('!!window.resumeWrite')
    page.evaluate("async()=>{window.latest=await replaceEntry('/other.edited.wav');resumeWrite()}")
    expect(editor).to_contain_text('Could not save audio')
    assert page.evaluate("""async()=>{
        const {files}=await workspaceMirrorContext();
        return window.latest===(await files.stat('/other.edited.wav')).acceptedRevision;
    }""")
    action('WAV save options…')
    page.get_by_label('WAV precision').select_option('pcm24')
    button('Done').click()
    save_as('rescued.wav')
    saved('rescued.wav')
    check_pcm('rescued.wav', 'other.wav', 3)
    page.evaluate("""async()=>{
        const {files}=await workspaceMirrorContext();
        await files.write('/Audio/test.wav',(await files.read('/tone.wav')).data,null);
    }""")
    action('Open from temporary files')
    button('Open folder Audio').click()
    choose('test.wav')
    save_as('local.wav')
    saved('Audio/local.wav')
    check_pcm('Audio/local.wav', 'tone.wav', 3)
    action('Open from temporary files')
    button('Open folder Audio').click()
    choose('local.wav')
    assert all(read(name) == data for name, data in originals.items())


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(service_workers='block', viewport={'width': 1500, 'height': 900})
        context.route('**/*', serve)
        context.route_web_socket('**/*', lambda socket: socket.close())
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        exercise(page)
        assert not errors, errors
        browser.close()
        print('Guest WAV opening, playback, filenames, stale selections and PCM checks passed.')
