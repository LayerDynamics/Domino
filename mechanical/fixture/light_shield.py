"""Freestanding slide-over screen for the 22.2 and 22.7 mm light trays."""
from light import box, export
# U in cross-section. Both end openings stay clear for cables.
for height in (14,24):
    outer=box(30,27.5,height)
    opening=box(32,23.5,height+1).translate((0,0,-3))
    shield=outer-opening
    # Print roof down. Flip to use, or rotate on desk for a side screen.
    assert abs(shield.volume()-30*(4*(height-2)+27.5*2))<0.01
    export('light-shield-'+str(height),shield.rotate((180,0,0)))
