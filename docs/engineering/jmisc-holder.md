# JMISC tray guide and removable cap

**Prototype only. Keep power disconnected.** The tray guides the male end
of the stock Samtec FFMD-08-T-12.00-01-F-N onto Media Carrier J9 positions
43–58. The cap restrains the seated plug under the bonnet. Neither part
extends beneath the plug into the receptacle. The tray must be installed
before the cable for the orientation check to work.

## Part preparation

Use separate dielectric parts for `BoardTray` and `JMISCHolder`. The latter
is the removable cap. Keep supports, burrs and seams off the channel,
ribbon sill and cap bearing surfaces. Measure after final processing.
Dimensions below are in millimetres, in the neutral assembly frame.

| Feature | Nominal dimension | Inspection |
|---|---:|---|
| Guide opening | 3.54 × 14.90 | Check position relative to J9 and width through insertion travel |
| Raised +X wall | 1.40 thick | Check for bow or gaps behind the cable exit |
| −X ribbon outlet | 11.26 wide, extends to X −7.10 from the J9 group centre | Keep the 1.55 thick sill smooth and free of sharp edges |
| Cap flanges | 1.60 thick | Seat both on the tray at Z 241 without rocking |
| Cap underside | Z 239.70 | Check clearance over the fully seated housing |
| Bonnet stop | Z 246.55 | Check the 0.45 nominal gap and retention at maximum actual travel |

The [FFMD drawing](https://suddendocs.samtec.com/prints/ffmd-xx-x-xx.xx-01-x-x-xxx-mkt.pdf)
allows 0.25 cut-edge overhang and 5.08 ± 0.25 housing height. At the
nominal J9 face Z 234.106, maximum body height leaves 0.264 under the cap.
Minimum height plus bonnet travel could permit 1.214 of plug lift.
Verify engagement throughout that travel before qualifying retention.

## Fit and orientation checks

1. Measure the actual transfer plug. The FFMD-08-S comparison model has
   a 3.048 wide body. Its 0.492 total side play in this guide leaves
   about 0.12 per side when centered with the maximum cut edge on +X.
   Check that the widest housing, cut edge, printed variation and J9
   registration error fit through the narrowest opening without pin load.
2. Subtract the smallest measured housing width from the widest channel.
   That gap must stay below the minimum **compressed** ribbon thickness
   under the insertion load. The [Samtec ribbon drawing](https://suddendocs.samtec.com/prints/cb-xx-30-7-38-025-gr.pdf)
   gives a 0.635 uncompressed minimum, leaving 0.143 against the comparison
   gap. Compression, flex, misalignment and manufacturing error can consume
   that margin. Confirm that reversed and shifted approaches stop before
   electrical contact with an unpowered test fixture. Do not force the plug.
3. With the bonnet off, verify pin 1 and the cable map. Lower the plug
   straight into the tray with the ribbon exiting −X. Check full seating,
   strain relief, cable bend and the complete route past J204.
4. Fit the cap with its flanges extending toward −X. Confirm both shoulders
   seat without pinching the cable. The bonnet limits upward motion.
   Remove in reverse order using the plug body, never the ribbon.

Qualification requires the exact transfer assembly, measured fit, service
and retention checks, and verified cable clearance on the installed route.

## Seven-board ribbon routing study

Use `tools/p4_jmisc_route.py` in the neutral head frame. With FreeCAD and
NumPy available, `envelope(length)` builds a ruled compound using the
maximum 10.3378 × 0.7366 mm ribbon section. Sweep free lengths 295.525,
298.700 and 301.875 mm. The envelope includes the straight ribbon portions
of the FFMD-08-T-12.00-01-F-N STEP. Its two ends must be positioned
separately. The J201 socket exits toward +X at Z 205.3358 assuming a
seated top at Z 206.555. The J9 plug exits toward −X at Z 238.1195.

At J201 use a 4.35 mm centerline lead and a 2.60 mm first bend radius.
The skewed edge stays straight for over 3.39 mm. At J9 retain a 3.40 mm
straight. Both exceed the supplied 3.302 mm stubs. The chosen bends,
including the 1.40 mm radius near J9, still need physical qualification.

The nominal study clears the ADC73 plug by 0.239 mm and the revised J204
centerline by 3.527 mm. The J204 jacket gap depends on the assumed 1.65 mm
radius. On tray revision `7199ebfa29ed` the J9 turn intersected the outlet
by 23.057 mm³. Revision `7b7cdef89dc4` extends the outlet 1.55 mm toward
−X without changing its width or the cap seats. The reopened tray clears
the nominal ribbon envelope by 0.408 mm. Check the printed outlet and
actual cable bends before relying on these CAD clearances.
