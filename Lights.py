#sudo /home/jhays/wsenv/bin/python3 /home/jhays/Documents/PythonCode/LightsOnKeys.py -c 


import rtmidi
from rpi_ws281x import PixelStrip, Color
import time
import sys
import select
import termios
import tty
import time
import random
import colorsys


LED_COUNT = 73
LED_PIN = 18
LED_CONVERSION = [0,1,2,3,3,4,5,6,7,8,8,9,10,11,12,12,13,14,15,16,17,18,18,19,20,21,22,22,23,24,25,26,27,28,28,29,30,31,32,32,33,34,35,36,37,37,38,39,40,41,42,42,43,44,45,46,47,47,48,49,50,51,52,52,53,54,55,56,56,57,58,59,60,61,61,62,63,64,65,66,66,67,68,69,70,71,71,72]

current_mode = "simple"
color_mode = "static"
current_color = 'purple'
max_light = .5




strip = PixelStrip(LED_COUNT, LED_PIN)
strip.begin()


HIGHEST_NOTE = 108
LOWEST_NOTE = 21


ambient_light = 0.01
led_states = [{'hue' : 0.0, 'sat' : 1.0, 'light' : ambient_light , 'fading_out': False} for _ in range(88)]

FADE_STEP = .01 
UPDATE_INTERVAL = 0.0005 


def note_to_led_index(note):
    return LED_CONVERSION[note]
        
def is_cmd_data():
    return select.select([sys.stdin], [], [], 0) == ([sys.stdin], [], [])
                          
def getch():

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ch


#-----------HANDLE DISPLAY--------------------------



def light_on_led(index, color, sat=1, light=max_light):
    if light < 0:
        light = 0
        led_states[index]['fading_out'] = False
        return
    if light>max_light:
        light = max_light

    if color == 'white':
        print("here")
        light = 1
        
    hue = get_color_hue(color)
    led_states[index]['hue'] = hue
    led_states[index]['sat'] = sat
    led_states[index]['light'] = light
    led_color = hsl_to_color(hue, sat, light)
    led_states[index]['fading_out'] = False
    strip.setPixelColor(index, led_color)

def start_fade_out(index):
    led_states[index]['fading_out'] = True

def update_fades():
    updated = False
    
    for i, state in enumerate(led_states):
        
        if state['fading_out'] and state['light'] > ambient_light:
            
            state['light'] -= FADE_STEP
            if state['light'] <= ambient_light:
                state['light'] = ambient_light
                state['fading_out'] = False
            strip.setPixelColor(i, hsl_to_color(state['hue'], state['sat'], state['light']))
            updated = True
    if updated:
        strip.show()






#----------------------------------------------------

#-------------- HANDLE COLOR LOGIC-----------------------


colors = {
    "red":        0,
    "orange":     30,
    "gold":       45,
    "yellow":     60,
    "lime":       75,
    "green":      120,
    "teal":       150,
    "cyan":       180,
    "sky blue":   200,
    "blue":       240,
    "indigo":     275,
    "purple":     300,
    "magenta":    320,
    "pink":       340,
    "crimson":    350,
    "white":      45,
}


colors_list = list(colors)

def get_color_hue(color = current_color):
    global colors
    global current_color
    if color_mode == 'static':
        return colors[color]
    elif color_mode == 'random':
        print("this isnt random yet. FIX IT")
        return colors[color]




def hsl_to_color(h, s, l):
    if h > 1.0:
        h = h / 360.0 
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return Color(int(r * 255), int(g * 255), int(b * 255))




#---------------------------------------------------------



#-------------- HANDLE MODE LOGIC-----------------------



def simple(note, velocity):
    light_on_led(note_to_led_index(note), current_color, 1, velocity/127)


active_ripples = []
is_active_ripples = False
ripple_delay = 1
ripple_decay = .005
def ripple(note,velocity):
    global current_color
    active_ripples.append({
        'center':note,
        'velocity':velocity,
        'hue': current_color,
        'start_time':time.monotonic(),
        'distance': 0,
        'color':get_color_hue()
    })
    light_on_led(note_to_led_index(note), current_color)

def update_ripples():
    delete_list =[]
    for i in range(len(active_ripples)):
        now=time.monotonic()
        center_note = active_ripples[i]['center']
        center = note_to_led_index(center_note)
        active_ripples[i]['distance'] +=1
        distance = active_ripples[i]['distance']
        velocity=active_ripples[i]['velocity']
        color = active_ripples[i]['color']
        if active_ripples[i]['start_time'] * distance - now >= ripple_delay:
            updated = False
            for j in range(distance):
                if center - distance > 0 :
                    light_on_led(center - distance, color, 1, max_light - ripple_decay *distance)
                    start_fade_out(center-distance)
                    updated = True
                    
                if center + distance <= 87:
                    light_on_led(center + distance, color, 1, max_light - ripple_decay * distance)
                    start_fade_out(center+distance)
                    updated = True
            if not updated:
                delete_list.append(i)
                print("deleted a effect")
            
                


    for i in delete_list:
        if i < len(active_ripples):
            active_ripples.pop(i)
            
                
    
def play_current_mode(note, velocity):
    note = note
    velocity = velocity
    if current_mode == "simple":
        simple(note, velocity)
    elif current_mode == 'ripple':
        ripple(note, velocity)
    elif current_mode == 'random':
        simple(note, velocity)
        print("this is wrong but it should be random. FIX IT BROTHA")
    
    



#---------------------------------------------------------



#------------HANDLE SWITCHING MODES----------------------

settings_mode = False

colors_list = list(colors)

swipe_in_progress = False
swipe_delay = .001

swipe_index = 0 
last_swipe_time = time.monotonic()


def toggle_settings_mode():
    global settings_mode
    global active_ripples
    settings_mode = not settings_mode
    if settings_mode:
        display_settings_mode()
    else:
        for i in range(LED_COUNT):
            light_on_led(i, current_color)
            start_fade_out(i)
        active_ripples = []
        




def all_leds_off():
    global current_color
    for i in range(LED_COUNT):
        start_fade_out(i)
    strip.show()




def handle_swipe(now):
    global swipe_in_progress, last_swipe_time, swipe_index
    if swipe_in_progress and now - last_swipe_time>= swipe_delay:
       
        if swipe_index < LED_COUNT:
            light_on_led(swipe_index, 127)
            led_states[swipe_index]['fading_out'] = True
            strip.show()
            swipe_index += 1
        else:
            swipe_in_progress = False
        last_swipe_time = now

def display_settings_mode():
    global current_color
    global colors
    global colors_list
    for i in range(LED_COUNT):
        light_on_led(i, 'white')
        print('Worked')
    for j in range(len(colors_list)):
        light_on_led(j+1, colors_list[j])

    light_on_led(26, 'red')
    light_on_led(27, 'green')

def change_color_setting(option):
    global current_color
    print("Changed color to: ", current_color)
    current_color = colors_list[option]

def change_ambient_light(amount):
    global ambient_light
    global max_light
    ambient_light += amount
    if ambient_light<0:
        ambient_light = 0
    if ambient_light >max_light:
        ambient_light = max_light


#-----------------------------------------------------


def set_ambient_light():
    for i in range(LED_COUNT):
        light_on_led(i, current_color, 1, ambient_light)
    strip.show()
set_ambient_light()

def midi_callback(event, data=None):
    message, _ = event
    status = message[0] & 0xF0
    note = message[1] - 21
    velocity = message[2]


    if status == 0xB0 and message[1] == 64: 
        pedal_value = message[2]
        if pedal_value >= 64:
            print("Pedal pressed")
        else:
            print("Pedal released")
        return
    if note < 0 or note > 87:
        print("Somehow you got out of bounds dawg... Note: ", note)
        return

    
    if status == 0x90 and message[2] > 0:

        if note == 0 or note == 87:
            toggle_settings_mode()
            
            
        
        
        
        if settings_mode:
            if note > 0 and note < len(colors_list) + 1:
                change_color_setting(note - 1)
            elif note == 31:
                change_ambient_light(-.1)
            elif note == 32:
                change_ambient_light(.1)
        else:
            play_current_mode(note, velocity)
        strip.show()
    elif status == 0x80 or (status == 0x90 and message[2] == 0):
        if note == 0 or note == 87:
            toggle_settings_mode()
        if not settings_mode:
            start_fade_out(note_to_led_index(note))

midi_in = rtmidi.MidiIn()
ports = midi_in.get_ports()
if not ports:
    print("No MIDI ports found.")
    exit()

print("Available MIDI ports:", ports)
midi_in.open_port(1)
midi_in.set_callback(midi_callback)

print("Listening for MIDI... Press Ctrl+C to exit.")


try:
    while True:
        

        now = time.monotonic()
        
        handle_swipe(now)

        if is_cmd_data():
            c = getch()
              
            if c == ' ':
                play_current_mode(25,127)
                start_fade_out(note_to_led_index(25))
                          
        if len(active_ripples) > 0:
            update_ripples() 

        update_fades()
        time.sleep(UPDATE_INTERVAL)
except KeyboardInterrupt:
    print("Exiting, turning off LEDs.")
    for i in range(LED_COUNT):
        strip.setPixelColor(i, Color(0, 0, 0))
    strip.show()
