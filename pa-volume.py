import tkinter as tk
from tkinter import *
from tkinter import scrolledtext
import tkinter.font as tkfont
import os
from subprocess import PIPE, run

window = tk.Tk()
window.title('Volume Control')
window.minsize(width=500, height=420)

for _fname in ('TkDefaultFont', 'TkTextFont', 'TkFixedFont', 'TkMenuFont', 'TkHeadingFont'):
    _f = tkfont.nametofont(_fname)
    _f.config(size=round(abs(_f.cget('size')) * 1.5))
volume = DoubleVar()
devices = {}
txtInfo = None

def command(commands):
    result = run(commands, stdout=PIPE, stderr=PIPE, universal_newlines=True)
    return result.stdout

def getSinks():
    return command(['pactl', 'list', 'sinks'])

def getDevices():
    devices.clear()
    data = getSinks()
    currentIndex = ''
    for line in data.split('\n'):
        li = line.strip()
        if li.startswith('Sink #'):
            currentIndex = li.replace('Sink #', '')
        if li.startswith('Description:'):
            key = li.replace('Description:', '').strip()
            devices[key] = currentIndex

def getDeviceInfo(sinkIndex):
    data = getSinks()
    currentIndex = None
    inTarget = False
    inProperties = False
    info = {}
    for line in data.split('\n'):
        li = line.strip()
        if li.startswith('Sink #'):
            currentIndex = li.replace('Sink #', '')
            inTarget = (currentIndex == sinkIndex)
            inProperties = False
            continue
        if not inTarget:
            continue
        if li == 'Properties:':
            inProperties = True
            continue
        if li == 'Formats:':
            break
        if inProperties:
            if ' = ' in li:
                key, _, val = li.partition(' = ')
                info[key.strip()] = val.strip().strip('"')
        else:
            for field in ['State', 'Driver', 'Sample Specification',
                          'Channel Map', 'Flags', 'Latency', 'Mute', 'Monitor Source']:
                if li.startswith(field + ':'):
                    info[field] = li[len(field) + 1:].strip()
                    break
    return info

def formatDeviceInfo(info):
    sections = [
        ('General', [
            ('State',       'State'),
            ('Mute',        'Mute'),
            ('Driver',      'Driver'),
            ('Latency',     'Latency'),
            ('Sample Spec', 'Sample Specification'),
            ('Channels',    'Channel Map'),
            ('Flags',       'Flags'),
            ('Monitor',     'Monitor Source'),
        ]),
        ('Hardware', [
            ('Vendor',      'device.vendor.name'),
            ('Product',     'device.product.name'),
            ('Card',        'alsa.card_name'),
            ('Card (full)', 'alsa.long_card_name'),
            ('Bus Path',    'device.bus_path'),
            ('Form Factor', 'device.form_factor'),
        ]),
        ('ALSA', [
            ('Name',        'alsa.name'),
            ('Driver',      'alsa.driver_name'),
            ('Card #',      'alsa.card'),
            ('Device #',    'alsa.device'),
            ('Subdevice',   'alsa.subdevice_name'),
            ('Bit Depth',   'alsa.resolution_bits'),
        ]),
        ('Profile', [
            ('Profile',       'device.profile.description'),
            ('Access Mode',   'device.access_mode'),
            ('Buffer Size',   'device.buffering.buffer_size'),
            ('Fragment Size', 'device.buffering.fragment_size'),
        ]),
    ]
    lines = []
    for section_name, fields in sections:
        section_lines = []
        for label, key in fields:
            if key in info:
                section_lines.append(f'  {label + ":":<16}{info[key]}')
        if section_lines:
            lines.append(f'[{section_name}]')
            lines.extend(section_lines)
            lines.append('')
    return '\n'.join(lines).rstrip()

def volumeChanged(self):
    lbDevices = window.children['lbDevices']
    if not lbDevices.curselection():
        return
    strVolume = str(int(volume.get()))
    selected = lbDevices.curselection()[0]
    key = lbDevices.get(selected)
    sink = devices[key]
    os.system('pactl set-sink-volume ' + sink + ' ' + strVolume + '%')

def itemChanged(event):
    if not event.widget.curselection():
        return
    selected = event.widget.curselection()[0]
    key = event.widget.get(selected)
    data = getSinks()
    currentIndex = ''
    for line in data.split('\n'):
        li = line.strip()
        if li.startswith('Sink #'):
            currentIndex = li.replace('Sink #', '')
        if li.startswith('Volume:') and currentIndex == devices[key]:
            parts = li.split('/')
            if len(parts) >= 2:
                value = int(parts[1].replace('%', '').strip())
                window.children['scVolume'].set(value)
            break

    info = getDeviceInfo(devices[key])
    txtInfo.config(state=NORMAL)
    txtInfo.delete('1.0', END)
    txtInfo.insert(END, formatDeviceInfo(info))
    txtInfo.config(state=DISABLED)

def updateDevices(lb):
    lb.delete(0, END)
    for key in devices:
        lb.insert(END, key)

def main():
    getDevices()
    volume.set(0)

    Grid.rowconfigure(window, 0, weight=0)
    Grid.rowconfigure(window, 1, weight=0)
    Grid.rowconfigure(window, 2, weight=1)
    Grid.columnconfigure(window, 0, weight=1)

    lbDevices = Listbox(window, name='lbDevices', height=4)
    lbDevices.bind('<<ListboxSelect>>', itemChanged)

    scVolume = Scale(window, from_=0, to=200, orient=HORIZONTAL,
                     variable=volume, command=volumeChanged, name='scVolume')

    global txtInfo
    txtInfo = scrolledtext.ScrolledText(window, height=14,
                                        font=('Monospace', 14), state=DISABLED,
                                        wrap=NONE)

    lbDevices.grid(row=0, column=0, sticky='nsew', padx=4, pady=(4, 0))
    scVolume.grid(row=1, column=0, sticky='ew',    padx=4)
    txtInfo.grid( row=2, column=0, sticky='nsew',  padx=4, pady=(0, 4))

    updateDevices(lbDevices)
    if lbDevices.size() > 0:
        lbDevices.select_set(0)
        lbDevices.activate(0)
        e = Event()
        e.widget = lbDevices
        itemChanged(e)

    window.mainloop()

if __name__:
    main()
