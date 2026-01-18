import wave
import struct
import math

def generate_beep(filename="beep.wav", duration=0.2, freq=880):
    sample_rate = 44100
    num_samples = int(duration * sample_rate)
    
    with wave.open(filename, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        
        for i in range(num_samples):
            # Fade in/out to avoid clicks
            fade = 1.0
            if i < 400: fade = i / 400
            if i > num_samples - 400: fade = (num_samples - i) / 400
            
            value = int(32767 * fade * math.sin(2 * math.pi * freq * i / sample_rate))
            wav.writeframesraw(struct.pack('<h', value))

if __name__ == "__main__":
    generate_beep("/home/w/.gemini/antigravity/scratch/Desktop/vision_console/assets/beep.wav", duration=0.1, freq=1000)
    generate_beep("/home/w/.gemini/antigravity/scratch/Desktop/vision_console/assets/confirm.wav", duration=0.3, freq=1500)
