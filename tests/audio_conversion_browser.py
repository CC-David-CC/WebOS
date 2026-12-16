"""Exercise Files with the installed FFmpeg worker in isolated Chromium guest tabs."""
import base64
import io
from urllib.parse import urlsplit
import wave

from playwright.sync_api import expect, sync_playwright

from audio_file_browser import ORIGIN, serve, tone


def exercise(page):
    page.set_default_timeout(30_000)
    page.goto(ORIGIN + '/')
    page.locator('button[title^="files:"]').click()
    files = page.locator('.window[data-app-id="files"]')
    audio = tone(523)

    def read(path):
        data = page.evaluate("""async path => {
          const {files} = await workspaceMirrorContext();
          const {data} = await files.read('/' + path);
          let result = '';
          for (let i=0;i<data.length;i+=8192) result += String.fromCharCode(...data.subarray(i,i+8192));
          return btoa(result);
        }""", path)
        return base64.b64decode(data)

    def button(root, label):
        return root.get_by_role('button', name=label, exact=True).last

    with page.expect_file_chooser() as picker:
        button(files, 'Upload').click()
    picker.value.set_files(dict(name='Recording.wav', mimeType='audio/wav', buffer=audio))
    files.get_by_text('Recording.wav', exact=True).first.click()
    dialog = page.get_by_role('dialog', name='Convert audio')

    def open_dialog():
        button(files, 'Convert').click()
        expect(dialog).to_be_visible()
        assert dialog.evaluate('d => d.scrollWidth <= d.clientWidth && d.getBoundingClientRect().right <= innerWidth')

    def convert(name):
        open_dialog()
        dialog.get_by_label('New filename').fill(name)
        button(dialog, 'Convert').click()
        save = button(dialog, 'Save new copy')
        save.wait_for(timeout=70_000)
        expect(dialog).to_contain_text('No file has been created')
        expect(files.get_by_text(name, exact=True)).to_have_count(0)
        save.click()
        button(dialog, 'Open copy').wait_for()
        expect(dialog).to_contain_text('Download this temporary copy')

    open_dialog()
    button(dialog, 'Cancel').click()
    expect(dialog).to_have_count(0)
    convert('Lossless.flac')
    encoded = read('Lossless.flac')
    assert encoded.startswith(b'fLaC') and read('Recording.wav') == audio
    button(dialog, 'Done').click()
    # The saved row becomes the next selected source.
    convert('Restored.wav')
    restored = read('Restored.wav')
    with wave.open(io.BytesIO(audio)) as original, wave.open(io.BytesIO(restored)) as saved:
        assert saved.getnframes() == 44_100 and saved.getframerate() == 44_100
        assert saved.getsampwidth() == 2 and saved.getnchannels() == 1
        assert original.readframes(44_100) == saved.readframes(44_100)
    button(dialog, 'Open copy').click()
    editor = page.locator('.window[data-app-id="audio-editor"]').last
    expect(editor.locator('.audio-editor')).to_contain_text('44100 Hz', timeout=45_000)
    expect(editor.locator('.window-caption')).to_contain_text('Restored.wav')
    assert read('Recording.wav') == audio and read('Lossless.flac') == encoded


if __name__ == '__main__':
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for width in (1366, 390):
            phone = width == 390
            context = browser.new_context(viewport=dict(width=width, height=844), service_workers='block',
                                          has_touch=phone, is_mobile=phone)
            errors, visited = [], set()

            def local(route):
                url = route.request.url
                if not url.startswith(ORIGIN + '/') or route.request.method != 'GET':
                    errors.append('unexpected request')
                    return route.abort()
                visited.add(urlsplit(url).path)
                return serve(route)

            context.route('**/*', local)
            context.route_web_socket('**/*', lambda ws: ws.close())
            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            try:
                exercise(page)
                assert any('/ffmpeg/' in p and p.endswith('.wasm') for p in visited)
                assert not errors, errors
                print('PASS Files conversion, exact samples and Open copy', width)
            finally:
                context.close()
        browser.close()
