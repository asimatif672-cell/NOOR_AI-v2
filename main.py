import os, json, time, threading, ssl, urllib.request
import certifi
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image as KImage
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import mainthread, Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.utils import platform

from mood import detect_user_mood, VOICE_STYLE

Window.clearcolor = (0.035, 0.055, 0.12, 1)
BLUE = (0.22, 0.42, 0.82, 1)
PANEL = (0.075, 0.11, 0.21, 1)
WHITE = (0.92, 0.95, 1, 1)

HERE = os.path.dirname(os.path.abspath(__file__))
AV = os.path.join(HERE, "assets", "avatars")
KEY_FILE = os.path.join(HERE, "api_key.txt")

SYSTEM = (
    "Tum Noor ho, ek pyaari, asli insaan jaisi dost. Hindi ya Roman Urdu mein, "
    "bilkul natural andaaz mein baat karo, jaise dost phone par karta hai. "
    "Jawab chhote rakho, 1 se 2 jumle. Robot jaisa mat bolo. "
    "Kabhi kabhi 'hmm', 'achha', 'arre' jaise lafz bhi use karo. "
    "Jawab ke bilkul shuru mein ek tag lagao: [happy], [angry], [sad] ya [cute], "
    "jo tumhare apne mood ko dikhaye. Us tag ke baad seedha jawab likho."
)


def read_key():
    try:
        return open(KEY_FILE).read().strip()
    except Exception:
        return ""


class NoorApp(App):
    selected = StringProperty("avatar_01.png")

    def build(self):
        self.title = "NOOR AI"
        self.history = []
        self.listen_started = 0
        self.tts = None
        self.sm = ScreenManager()
        self.home = Screen(name="avatars")
        self.chat = Screen(name="chat")
        self.sm.add_widget(self.home)
        self.sm.add_widget(self.chat)
        self.build_avatars()
        self.build_chat()
        if platform == "android":
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.RECORD_AUDIO, Permission.INTERNET])
            from jnius import autoclass
            self.PythonActivity = autoclass("org.kivy.android.PythonActivity")
            TTS = autoclass("android.speech.tts.TextToSpeech")
            self.tts = TTS(self.PythonActivity.mActivity, None)
        return self.sm

    def build_avatars(self):
        root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        root.add_widget(Label(text="[b]NOOR AI[/b]\nApna companion chuno", markup=True,
                              color=WHITE, font_size=dp(22), size_hint_y=None, height=dp(70)))
        grid = BoxLayout(orientation="vertical", spacing=dp(6))
        for row in range(4):
            line = BoxLayout(spacing=dp(6))
            for col in range(3):
                n = row * 3 + col + 1
                cell = BoxLayout(orientation="vertical", spacing=dp(2))
                cell.add_widget(KImage(source=os.path.join(AV, "avatar_%02d.png" % n),
                                       allow_stretch=True, keep_ratio=True))
                b = Button(text="Avatar %d" % n, size_hint_y=None, height=dp(36),
                           background_normal="", background_color=BLUE, color=WHITE,
                           font_size=dp(12))
                b.bind(on_release=lambda btn, num=n: self.choose(num))
                cell.add_widget(b)
                line.add_widget(cell)
            grid.add_widget(line)
        root.add_widget(grid)
        self.home.add_widget(root)

    def choose(self, n):
        self.selected = "avatar_%02d.png" % n
        self.avatar.source = os.path.join(AV, self.selected)
        self.sm.current = "chat"
        self.status.text = "Mic dabao aur bolo"

    def build_chat(self):
        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        header = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(8))
        self.avatar = KImage(source=os.path.join(AV, "avatar_01.png"),
                             size_hint_x=None, width=dp(56))
        header.add_widget(self.avatar)
        header.add_widget(Label(text="[b]NOOR AI[/b]\nVoice Chat", markup=True,
                                color=WHITE, halign="left"))
        back = Button(text="Avatars", size_hint_x=None, width=dp(85),
                      background_normal="", background_color=BLUE)
        back.bind(on_release=lambda *_: setattr(self.sm, "current", "avatars"))
        header.add_widget(back)
        root.add_widget(header)
        self.status = Label(text="Ready", color=(0.6, 0.75, 1, 1),
                            size_hint_y=None, height=dp(26))
        root.add_widget(self.status)
        sv = ScrollView()
        self.log = Label(text="Assalamualaikum! Main Noor hoon. Neeche mic dabao aur bolo.",
                         color=WHITE, halign="left", valign="top", size_hint_y=None)
        self.log.bind(width=lambda i, w: setattr(i, "text_size", (w, None)))
        self.log.bind(texture_size=lambda i, s: setattr(i, "height", s[1]))
        sv.add_widget(self.log)
        root.add_widget(sv)
        self.mic = Button(text="Bolo (Mic)", size_hint_y=None, height=dp(70),
                          font_size=dp(22), background_normal="", background_color=BLUE)
        self.mic.bind(on_release=self.listen)
        root.add_widget(self.mic)
        self.chat.add_widget(root)

    @mainthread
    def set_status(self, t):
        self.status.text = t

    @mainthread
    def add_log(self, t):
        self.log.text += "\n\n" + t

    def listen(self, *_):
        if platform != "android":
            self.set_status("Mic sirf Android par chalta hai.")
            return
        if not read_key():
            self.set_status("api_key.txt mein Gemini key daalo.")
            return
        from jnius import autoclass, PythonJavaClass, java_method
        from android.runnable import run_on_ui_thread
        Intent = autoclass("android.content.Intent")
        RS = autoclass("android.speech.RecognizerIntent")
        SR = autoclass("android.speech.SpeechRecognizer")
        act = self.PythonActivity.mActivity
        app = self

        class Listener(PythonJavaClass):
            __javainterfaces__ = ["android/speech/RecognitionListener"]
            __javacontext__ = "app"

            @java_method("(Landroid/os/Bundle;)V")
            def onResults(self, results):
                lst = results.getStringArrayList(SR.RESULTS_RECOGNITION)
                if lst is not None and lst.size() > 0:
                    app.got_text(lst.get(0))

            @java_method("(I)V")
            def onError(self, e):
                app.set_status("Samajh nahi aaya, dobara bolo.")

            @java_method("(Landroid/os/Bundle;)V")
            def onReadyForSpeech(self, p):
                app.listen_started = time.time()
                app.set_status("Sun rahi hoon...")

            @java_method("()V")
            def onBeginningOfSpeech(self): pass
            @java_method("(F)V")
            def onRmsChanged(self, v): pass
            @java_method("([B)V")
            def onBufferReceived(self, b): pass
            @java_method("()V")
            def onEndOfSpeech(self): pass
            @java_method("(Landroid/os/Bundle;)V")
            def onPartialResults(self, b): pass
            @java_method("(ILandroid/os/Bundle;)V")
            def onEvent(self, t, b): pass

        @run_on_ui_thread
        def start():
            self.recognizer = SR.createSpeechRecognizer(act)
            self.listener = Listener()
            self.recognizer.setRecognitionListener(self.listener)
            i = Intent(RS.ACTION_RECOGNIZE_SPEECH)
            i.putExtra(RS.EXTRA_LANGUAGE_MODEL, RS.LANGUAGE_MODEL_FREE_FORM)
            i.putExtra(RS.EXTRA_LANGUAGE, "hi-IN")
            self.recognizer.startListening(i)

        start()

    @mainthread
    def got_text(self, text):
        secs = time.time() - self.listen_started if self.listen_started else 3
        mood = detect_user_mood(text, secs)
        self.log.text += "\n\nTum: " + text
        self.status.text = "Noor soch rahi hai..."
        threading.Thread(target=self.ask, args=(text, mood), daemon=True).start()

    def ask(self, text, user_mood):
        key = read_key()
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               "gemini-3.5-flash-lite:generateContent?key=" + key)
        system = (SYSTEM + " Abhi user ka andaaz: " + user_mood + ". "
                  "Gusse mein ho to narmi aur hamdardi se jawab do, udaas ho to dilasa do, "
                  "khush ho to saath mein khush ho jao.")
        self.history.append({"role": "user", "parts": [{"text": text}]})
        self.history = self.history[-11:]
        body = json.dumps({"system_instruction": {"parts": [{"text": system}]},
                           "contents": self.history}).encode()
        req = urllib.request.Request(url, data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            data = json.loads(urllib.request.urlopen(req, timeout=25,
                context=ssl.create_default_context(cafile=certifi.where())).read())
            parts = data["candidates"][0]["content"]["parts"]
            reply = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            self.history.append({"role": "model", "parts": [{"text": reply}]})
        except Exception:
            self.history.pop()
            reply = "[sad] Net ya key ka masla hai, dobara try karo."
        self.show_reply(reply)

    @mainthread
    def show_reply(self, reply):
        mood = "happy"
        for tag in ("happy", "angry", "sad", "cute"):
            if reply.lower().startswith("[" + tag + "]"):
                mood = tag
                reply = reply[len(tag) + 2:].strip()
                break
        self.log.text += "\n\nNoor: " + reply
        self.status.text = "Mic dabao aur bolo"
        if self.tts is not None:
            pitch, rate = VOICE_STYLE[mood]
            self.tts.setPitch(pitch)
            self.tts.setSpeechRate(rate)
            self.tts.speak(reply, 0, None, "noor")


if __name__ == "__main__":
    NoorApp().run()
