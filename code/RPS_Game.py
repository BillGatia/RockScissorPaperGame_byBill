import os
import random
import cv2
import sys

from utils_display import DisplayHand
from utils_mediapipe import MediaPipeHand
from utils_joint_angle import GestureRecognition

# Optional GUI dependencies
try:
    import tkinter as tk
    from tkinter import messagebox
    from PIL import Image, ImageTk
    TK_AVAILABLE = True
except Exception:
    TK_AVAILABLE = False


# Load mediapipe hand class
pipe = MediaPipeHand(static_image_mode=False, max_num_hands=2)

# Load display class
disp = DisplayHand(max_num_hands=2)

# Start video capture
cap = cv2.VideoCapture(0) # By default webcam is index 0

# Load gesture recognition class
gest = GestureRecognition(mode='eval')


# Helper: normalize gesture names to rock/paper/scissor
def map_to_rps(g):
    if g is None:
        return None
    g = str(g).lower()
    if g in ('fist', 'rock'):
        return 'rock'
    if g in ('five', 'paper'):
        return 'paper'
    if g in ('three', 'yeah', 'scissor', 'scissors'):
        return 'scissor'
    return None


# Fallback original OpenCV loop if GUI libs not available
def original_loop():
    counter = 0
    while cap.isOpened():
        ret, img = cap.read()
        if not ret:
            break

        # Flip image for 3rd person view
        img = cv2.flip(img, 1)

        # To improve performance, optionally mark image as not writeable to pass by reference
        img.flags.writeable = False

        # Feedforward to extract keypoint
        param = pipe.forward(img)
        # Evaluate gesture for all hands
        for p in param:
            if p['class'] is not None:
                p['gesture'] = gest.eval(p['angle'])

        img.flags.writeable = True

        # Display keypoint and result of rock paper scissor game
        cv2.imshow('Game:rock paper scissor', disp.draw_game_rps(img.copy(), param))

        key = cv2.waitKey(1)
        if key==27:
            break

    try:
        pipe.pipe.close()
    except Exception:
        pass
    try:
        cap.release()
    except Exception:
        pass
    cv2.destroyAllWindows()


if not TK_AVAILABLE:
    print('Tkinter or Pillow not available — running original OpenCV window.')
    original_loop()
else:
    class RPSApp:
        def __init__(self, root):
            self.root = root
            self.root.title('Rock Paper Scissor - Demo')

            # Left: video, Right: controls
            self.video_panel = tk.Label(root)
            self.video_panel.grid(row=0, column=0, rowspan=6, padx=6, pady=6)

            ctrl = tk.Frame(root)
            ctrl.grid(row=0, column=1, sticky='n', padx=6, pady=6)

            self.computer_lbl = tk.Label(ctrl, text='Computer', font=('Helvetica', 12))
            self.computer_lbl.pack(pady=(4,0))
            self.computer_img_lbl = tk.Label(ctrl)
            self.computer_img_lbl.pack(pady=4)

            self.score_player = 0
            self.score_comp = 0
            self.score_lbl = tk.Label(ctrl, text='Player: 0   Computer: 0', font=('Helvetica', 12))
            self.score_lbl.pack(pady=4)

            self.result_lbl = tk.Label(ctrl, text='Press Play', font=('Helvetica', 11))
            self.result_lbl.pack(pady=4)
            self.btn_start = tk.Button(ctrl, text='Start Camera', command=self.start)
            self.btn_start.pack(fill='x', padx=4, pady=2)
            self.btn_stop = tk.Button(ctrl, text='Stop Camera', command=self.stop, state='disabled')
            self.btn_stop.pack(fill='x', padx=4, pady=2)
            self.btn_play = tk.Button(ctrl, text='Play Round', command=self.play_round, state='disabled')
            self.btn_play.pack(fill='x', padx=4, pady=2)
            self.btn_reset = tk.Button(ctrl, text='Reset Score', command=self.reset_scores)
            self.btn_reset.pack(fill='x', padx=4, pady=2)
            self.btn_exit = tk.Button(ctrl, text='Exit', command=self.on_exit)
            self.btn_exit.pack(fill='x', padx=4, pady=(8,2))

            # Load gesture images from ../data/Gestures (best-effort)
            self.gesture_images = {}
            gestures_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'Gestures'))
            keywords = {
                'rock': ['rock', 'stone', 'fist', '拳', '石', '石头'],
                'paper': ['paper', 'five', '五', '布', '纸', '紙'],
                'scissor': ['scissor', 'scissors', '剪', '剪刀', 'three', 'yeah'],
            }
            if os.path.isdir(gestures_dir):
                for fn in os.listdir(gestures_dir):
                    ln = fn.lower()
                    fpath = os.path.join(gestures_dir, fn)
                    for key, kwlist in keywords.items():
                        if any(kw in ln for kw in kwlist) and key not in self.gesture_images:
                            try:
                                img = Image.open(fpath).convert('RGBA')
                                # Compatible resampling filter for different Pillow versions
                                try:
                                    resample_filter = Image.Resampling.LANCZOS
                                except Exception:
                                    resample_filter = getattr(Image, 'LANCZOS', getattr(Image, 'ANTIALIAS', None))
                                if resample_filter is not None:
                                    img.thumbnail((200,200), resample=resample_filter)
                                else:
                                    img.thumbnail((200,200))
                                self.gesture_images[key] = ImageTk.PhotoImage(img)
                            except Exception:
                                pass

            # Also try load overlay images (crown, loser) from same folder
            self.overlay_pil = {}
            overlay_keywords = {
                'crown': ['crown', '皇冠'],
                'loser': ['loser', '失败', 'lose'],
                'break_even': ['break_even', 'breakeven', 'tie', 'draw', '平手']
            }
            if os.path.isdir(gestures_dir):
                for fn in os.listdir(gestures_dir):
                    ln = fn.lower()
                    fpath = os.path.join(gestures_dir, fn)
                    for ok, kwlist in overlay_keywords.items():
                        if any(kw in ln for kw in kwlist) and ok not in self.overlay_pil:
                            try:
                                oimg = Image.open(fpath).convert('RGBA')
                                self.overlay_pil[ok] = oimg
                            except Exception:
                                pass
            # Try load waiting image (for the 3-second countdown/animation)
            self.waiting_pil = None
            waiting_kw = ['waiting', 'wait', 'ready']
            if os.path.isdir(gestures_dir):
                for fn in os.listdir(gestures_dir):
                    ln = fn.lower()
                    if any(kw in ln for kw in waiting_kw):
                        try:
                            wp = Image.open(os.path.join(gestures_dir, fn)).convert('RGBA')
                            # normalize to fixed size to avoid layout jitter
                            try:
                                res = getattr(Image, 'LANCZOS', getattr(Image, 'ANTIALIAS', None))
                                if res is not None:
                                    wp.thumbnail((200, 200), resample=res)
                                else:
                                    wp.thumbnail((200, 200))
                            except Exception:
                                wp.thumbnail((200, 200))
                            # ensure exact size (pad if necessary)
                            base = Image.new('RGBA', (200, 200), (0, 0, 0, 0))
                            bx = (200 - wp.width) // 2
                            by = (200 - wp.height) // 2
                            base.paste(wp, (bx, by), wp)
                            self.waiting_pil = base
                            self.waiting_base = base.copy()
                            break
                        except Exception:
                            pass

            # Create placeholders if some images missing
            from PIL import ImageDraw, ImageFont
            for k in ('rock','paper','scissor'):
                if k not in self.gesture_images:
                    img = Image.new('RGBA', (200,200), (245,245,245,255))
                    draw = ImageDraw.Draw(img)
                    try:
                        font = ImageFont.truetype('arial.ttf', 28)
                    except Exception:
                        # Ensure we have a usable font object across environments
                        try:
                            font = ImageFont.load_default()
                        except Exception:
                            font = None
                    txt = k.upper()
                    # Compute text size in a way that works for multiple Pillow versions
                    try:
                        w, h = draw.textsize(txt, font=font)
                    except Exception:
                        try:
                            if font is not None and hasattr(font, 'getsize'):
                                w, h = font.getsize(txt)
                            else:
                                bbox = draw.textbbox((0, 0), txt, font=font)
                                w = bbox[2] - bbox[0]
                                h = bbox[3] - bbox[1]
                        except Exception:
                            w, h = (100, 30)

                    draw.text(((200-w)/2, (200-h)/2), txt, fill=(30,30,30), font=font)
                    self.gesture_images[k] = ImageTk.PhotoImage(img)

            # State
            self.running = False
            self.player_gesture = None
            self.computer_choice = None
            # Overlay state (PIL.Image) and timer id
            self.overlay_current = None
            self._overlay_clear_id = None
            # Waiting animation state
            self.wait_anim_id = None
            self.wait_anim_start = None
            # opacity steps for pulsing animation (0..255)
            self.wait_opacity = [80, 220, 140, 255]
            self.waiting_tk_cache = None

        def start(self):
            if not cap.isOpened():
                cap.open(0)
            self.running = True
            self.btn_start.config(state='disabled')
            self.btn_stop.config(state='normal')
            self.btn_play.config(state='normal')
            self.update_frame()

        def stop(self):
            self.running = False
            self.btn_start.config(state='normal')
            self.btn_stop.config(state='disabled')
            self.btn_play.config(state='disabled')

        def reset_scores(self):
            self.score_player = 0
            self.score_comp = 0
            self._update_score_label()
            self.result_lbl.config(text='Scores reset')

        def _update_score_label(self):
            self.score_lbl.config(text=f'Player: {self.score_player}   Computer: {self.score_comp}')

        def play_round(self):
            # Computer randomly choose and display image
            # Start waiting animation (3 seconds), then pick and show computer choice
            self.result_lbl.config(text='Get ready...')
            # Show waiting image if available; otherwise show a placeholder
            if self.waiting_pil is not None:
                # start animation for 3000 ms
                self._start_wait_animation(duration=3000, interval=200)
            else:
                # Fallback: simple 3s delay then choose
                self.root.after(3000, self._end_wait_and_choose)

        def evaluate_round(self):
            player_raw = self.player_gesture
            player = map_to_rps(player_raw)
            comp = self.computer_choice
            if player is None:
                self.result_lbl.config(text='No gesture detected. Try again.')
                return

            # Decide winner (English)
            if player == comp:
                res_text = 'Tie'
                outcome = 'tie'
            elif player == 'rock':
                if comp == 'scissor':
                    res_text = 'Player wins'
                    outcome = 'player'
                else:
                    res_text = 'Computer wins'
                    outcome = 'computer'
            elif player == 'paper':
                if comp == 'rock':
                    res_text = 'Player wins'
                    outcome = 'player'
                else:
                    res_text = 'Computer wins'
                    outcome = 'computer'
            elif player == 'scissor':
                if comp == 'paper':
                    res_text = 'Player wins'
                    outcome = 'player'
                else:
                    res_text = 'Computer wins'
                    outcome = 'computer'
            else:
                res_text = 'Unknown'
                outcome = 'unknown'

            if outcome == 'player':
                self.score_player += 1
            elif outcome == 'computer':
                self.score_comp += 1

            self._update_score_label()
            self.result_lbl.config(text=f'You: {player.upper()}  |  Comp: {comp.upper()}  -> {res_text}')

            # Show overlay image for win/lose
            try:
                if outcome == 'player' and 'crown' in self.overlay_pil:
                    self._show_overlay(self.overlay_pil['crown'], duration=1500)
                elif outcome == 'computer' and 'loser' in self.overlay_pil:
                    self._show_overlay(self.overlay_pil['loser'], duration=1500)
                elif outcome == 'tie' and 'break_even' in self.overlay_pil:
                    self._show_overlay(self.overlay_pil['break_even'], duration=1500)
            except Exception:
                pass

        def update_frame(self):
            if not self.running:
                return
            ret, img = cap.read()
            if not ret:
                self.stop()
                return

            # Flip image for 3rd person view
            img = cv2.flip(img, 1)

            # To improve performance, optionally mark image as not writeable to pass by reference
            img.flags.writeable = False

            # Feedforward to extract keypoint (unchanged logic)
            param = pipe.forward(img)
            # Evaluate gesture for all hands
            for p in param:
                if p['class'] is not None:
                    p['gesture'] = gest.eval(p['angle'])

            # store first detected gesture for evaluation
            self.player_gesture = None
            for p in param:
                if p.get('gesture') is not None:
                    self.player_gesture = p['gesture']
                    break

            img.flags.writeable = True

            # Display keypoint and result of rock paper scissor game using existing drawer
            disp_img = disp.draw_game_rps(img.copy(), param)

            # Convert to PIL and show in Tkinter
            disp_img = cv2.cvtColor(disp_img, cv2.COLOR_BGR2RGB)
            from PIL import Image
            pil = Image.fromarray(disp_img)
            # Compatible resampling filter for different Pillow versions
            try:
                resample_filter = Image.Resampling.LANCZOS
            except Exception:
                resample_filter = getattr(Image, 'LANCZOS', getattr(Image, 'ANTIALIAS', None))
            if resample_filter is not None:
                try:
                    pil.thumbnail((640,480), resample=resample_filter)
                except TypeError:
                    pil.thumbnail((640,480), resample_filter)
            else:
                pil.thumbnail((640,480))
            # If overlay present, composite it onto the pil image
            if self.overlay_current is not None:
                try:
                    ov = self.overlay_current
                    # scale overlay to 40% of pil width
                    ow = int(pil.width * 0.4)
                    # maintain aspect
                    aspect = ov.width / ov.height if ov.height>0 else 1.0
                    oh = int(ow / aspect)
                    ov_resized = ov.resize((ow, oh), resample=Image.LANCZOS if hasattr(Image, 'LANCZOS') else Image.ANTIALIAS)
                    # paste at center with alpha
                    px = int((pil.width - ow) / 2)
                    py = int((pil.height - oh) / 2)
                    pil.paste(ov_resized, (px, py), ov_resized)
                except Exception:
                    pass

            imgtk = ImageTk.PhotoImage(pil)
            self.video_panel.imgtk = imgtk
            self.video_panel.config(image=imgtk)

            # schedule next frame
            self.root.after(15, self.update_frame)

        def on_exit(self):
            self.stop()
            try:
                pipe.pipe.close()
            except Exception:
                pass
            try:
                cap.release()
            except Exception:
                pass
            cv2.destroyAllWindows()
            self.root.quit()
        def _start_wait_animation(self, duration=3000, interval=200):
            # store start timestamp using time module
            import time
            self._wait_start_time = time.time()
            self._wait_duration = duration/1000.0
            self._wait_interval = interval
            self._wait_anim_step = 0
            # ensure we have a base waiting image
            if self.waiting_pil is None:
                self.root.after(int(duration), self._end_wait_and_choose)
                return
            # begin loop
            self._run_wait_frame()

        def _run_wait_frame(self):
            import time
            elapsed = time.time() - getattr(self, '_wait_start_time', 0)
            if elapsed >= getattr(self, '_wait_duration', 0):
                # finish
                self._end_wait_and_choose()
                return

            # compute opacity from cycle (fixed-size image, no resizing)
            opacity = self.wait_opacity[self._wait_anim_step % len(self.wait_opacity)]
            self._wait_anim_step += 1
            try:
                base = getattr(self, 'waiting_base', None) or self.waiting_pil
                img_alpha = base.copy()
                # set overall alpha to indicate beat (0-255)
                try:
                    img_alpha.putalpha(int(opacity))
                except Exception:
                    # fallback: create mask
                    mask = Image.new('L', img_alpha.size, int(opacity))
                    img_alpha.putalpha(mask)
                tkimg = ImageTk.PhotoImage(img_alpha)
                self.waiting_tk_cache = tkimg
                self.computer_img_lbl.config(image=tkimg)
            except Exception:
                pass

            # schedule next
            self.wait_anim_id = self.root.after(self._wait_interval, self._run_wait_frame)

        def _end_wait_and_choose(self):
            # cancel animation if running
            if self.wait_anim_id is not None:
                try:
                    self.root.after_cancel(self.wait_anim_id)
                except Exception:
                    pass
                self.wait_anim_id = None
            # pick computer choice and display
            try:
                self.computer_choice = random.choice(list(self.gesture_images.keys()))
                self.computer_img_lbl.config(image=self.gesture_images[self.computer_choice])
            except Exception:
                self.computer_choice = None
            # evaluate after short pause
            self.root.after(500, self.evaluate_round)
        def _show_overlay(self, pil_img, duration=1500):
            # set overlay PIL image and schedule clear
            self.overlay_current = pil_img
            if self._overlay_clear_id is not None:
                try:
                    self.root.after_cancel(self._overlay_clear_id)
                except Exception:
                    pass
            self._overlay_clear_id = self.root.after(duration, self._clear_overlay)

        def _clear_overlay(self):
            self.overlay_current = None
            self._overlay_clear_id = None

    # Launch app
    root = tk.Tk()
    app = RPSApp(root)
    root.protocol('WM_DELETE_WINDOW', app.on_exit)
    root.mainloop()
