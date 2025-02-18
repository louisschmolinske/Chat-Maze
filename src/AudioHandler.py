from pathlib import Path
import pygame
import queue
import sounddevice as sd
import soundfile as sf
import sys

class AudioHandler():

    def __init__(self):        
        # Setting up the PTT-input file
        self._file_user_input = Path(__file__).parent / "user_input.wav"
        self._file_user_input.resolve()

        if not self._file_user_input.exists():
            self._file_user_input.touch()

        # Accessing audio output file
        self._file_tts_out = Path(__file__).parent / "tts_out.wav"
        self._file_tts_out.resolve()

        # A queue for recording threads/methods
        self._record_queue = queue.Queue()

        # Flags to trigger audio inputs/outputs
        self.is_audio_ready = False

    def _record_callback(self, indata, status):
        """
        This is called (from a separate thread) for each audio block.

        Args:
            indata (_type_): idk what is this for (。・ω・。)
            status (_type_): idk what is this for (。・ω・。)
        """
        if status:
            print(status, file = sys.stderr)
        self._record_queue.put(indata.copy())

    def record_audio(self):
        print("[Push-To-Talk activated]")

        is_recording = True
        with sf.SoundFile(self._file_user_input,
                          mode= 'wb',
                          samplerate= 44100,
                          channels= 2) as file:
            with sd.InputStream(samplerate= 44100,
                                channels= 2,
                                callback= self._record_callback):
                while is_recording:
                    file.write(self._record_queue.get())
                    for event in pygame.event.get(pygame.KEYUP):
                        if event.key in [pygame.K_SPACE, pygame.KMOD_CTRL]:
                            print("[Push-To-Talk deactivated]")
                            is_recording = False
                            break

        self.is_audio_ready = True

    def play(self):
        """
        Plays recorded audio with chatGPT's answer.
        """

        # Preparing pygame stuff and playing the output
        pygame.mixer.music.load(self._file_tts_out)
        pygame.mixer.music.play()

        # idk what is this for (。・ω・。)
        clock = pygame.time.Clock()
        while pygame.mixer.music.get_busy():
            clock.tick(10)

        # Cleaning pygame stuff
        pygame.mixer.music.unload()