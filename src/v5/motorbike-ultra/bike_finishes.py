"""Surface roles for the original Ultra solids, before joint reassignment."""

# A colour can span several substrates. Match specific components first.
_OBJECT = {
    name: role for role, names in {
        'screen': ('Display',),
        'indicator': ('Power indicator',),
        'lens': ('Marker', 'Toe reflector'),
        'decal': ('Ivory pinstripe', 'Chevron', 'Band', 'Swing | Mark',
                  'Trail insignia', 'Safety badge', 'Trunk | stencil'),
        'grip': ('Grip', 'Inner flange', 'End ring', 'Footrest tread', 'Tread rib',
                 'Tang grip', 'Tank protector', 'Grip flute'),
        'seal': ('Dust seal', 'Hydraulic line', 'Control cable', 'Lamp gasket',
                 'Marker gasket', 'Fog seal', 'Supply cable', 'Return cable',
                 'Lower radiator hose', 'Swing | Chain guide', 'Fibre gasket',
                 'Cheek | gasket', 'Top case | rubber feet', 'Outboard | Weather seal',
                 'Trunk | Gasket', 'Vertical bumper', 'Splash flap'),
        'plastic': ('Air duct', 'Cowl release', 'Fairing vent', 'Console', 'Display bezel',
                    'Switchgear', 'Plug', 'Mirror shell', 'Seat pan', 'Battery drawer',
                    'Pull recess', 'Cooling slot', 'Tail | valance', 'Tail | turn pod',
                    'Rear | Mudguard', 'Swing | Chainguard'),
        'case': ('Outboard | Tub', 'Outboard | Lid', 'Outboard | Skid', 'Lid end',
                 'Side recess', 'Trunk | Body', 'Trunk | Lid', 'Trunk | Lower lip',
                 'Trunk | trim', 'Trunk | lid bead'),
        'strap': ('Belt | shadow', 'Belt | webbing', 'Trunk | strap'),
        'brass': ('Brass surround', 'Vertical divider', 'Cross divider', 'Fog reflector',
                  'Lamp surround', 'Hatch catch'),
        'chrome': ('Lower slider', 'Stanchion', 'Riser', 'Brake lever', 'Lever tip',
                   'Shock | Shaft', 'Output shaft', 'Exhaust rim'),
        'brushed': ('Exhaust band', 'Terminal bus', 'Terminal strap', 'Hatch face',
                    'Hatch upright', 'Radiator vane', 'Corner shoe', 'Buckle',
                    'Trunk | retainer', 'Trunk | cam lock',
                    'Trunk | heel', 'Trunk | handhold', 'Trunk | pull'),
        'cast': ('Axle boss', 'Caliper', 'Triple clamp', 'Light housing', 'Fog pod',
                 'Lever hinge', 'Swing | Casting', 'Swing | Boss', 'Pump housing',
                 'Radiator core', 'Cylinder head', 'Oil sump', 'Drive casting',
                 'Reduction gear box', 'Sump rib', 'Cooling flange', 'Distribution box'),
        'alloy': ('Forged pivot plate', 'Pivot boss', 'Leg pin', 'Footrest', 'Fuel cap',
                  'Trunk | Base', 'Trunk | key', 'Latch', 'Lock', 'Drive tooth'),
        'frame': ('Muffler bracket', 'Mirror stem', 'Swing | Brace', 'Swing | Stay',
                  'Rear | Stay', 'Saddle brace', 'Pannier support', 'Hanger',
                  'Rear tray', 'Plate | hanger', 'Plate | frame'),
    }.items() for name in names
}

_COLOR = {
    'windshield': 'glass', 'mirror': 'mirror', 'reflector': 'lens',
    'lamp': 'headlight', 'amber': 'signal', 'tail': 'taillight', 'red_btn': 'plastic',
    'yellow': 'paint', 'gold': 'paint', 'ochre': 'paint', 'ivory': 'enamel',
    'bone': 'enamel', 'stone': 'enamel', 'bronze': 'brass', 'brass': 'brass',
    'silver': 'brushed', 'nickel': 'brushed', 'rubber': 'seal', 'coal': 'plastic',
}


def finish(part: int, object_name: str, color: str) -> str:
    """Classify a source object. Blender adds numeric suffixes to repeated names."""
    base, dot, suffix = object_name.rpartition('.')
    name = base if dot and suffix.isdecimal() else object_name
    if name in _OBJECT:
        return _OBJECT[name]
    if name.startswith(('Mark | ', 'Caution')):
        return 'decal'
    if name == 'Rocker':
        return 'indicator' if color == 'amber' else 'plastic'
    if name == 'Trunk | buckle':
        return 'strap' if color == 'gun' else 'brushed'
    if part == 13:
        return 'seat'
    if part in (7, 8):
        if name.startswith('Tyre | '):
            return 'sidewall' if color == 'sidewall' else 'tread'
        if name.startswith('Alloy | '):
            return 'rim'
        if name.startswith('Rotor | '):
            return 'rotor'
        return 'alloy'
    if part == 5:
        return 'pipe'
    if part in (3, 6) and color in ('gun', 'slate', 'steel'):
        return 'frame'
    return _COLOR.get(color, 'alloy')
