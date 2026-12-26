# P4 expansion access and neck harness

Use domino-p4-harness.FCStd for assembly. The suffixes -sleep and -look are separate static configurations. The two service files isolate the underside and neck. The supplier geometry and source manifest are in mechanical/stock/P4-harness. Keep the existing P4 drive, Wrap and frame. Replace Pan, BoardTray and Bonnet as a set.

## Access from below

**Configuration limit.** Both approach paths are open in the three bare UNO Q harness assemblies. The later regulator loom assembly fits the ASX00083 Media Carrier, which occupies both paths. Neither socket is available for another plug with that carrier fitted. Preserve the camera path when evaluating future expansion hardware. Do not assume electrical pass-through.

The original port checks required archived harness poses. Recheck access against the installed P4 assembly.

![Two headers approaching the installed board](p4-under.png)

The two FTSH-130-01-L-DV models in MatingStudy are alignment references, not fitted hardware. They come from the [Arduino ASX00083 assembly](https://docs.arduino.cc/resources/models/ASX00083-step.zip). The expansion service file turns the pan upside down and moves the headers out 23 mm for visibility. In the complete assembly their tips stop about 0.53 mm short of the simplified socket faces. Do not order a loose SMT header as a cable plug.

* Each opening is 7.2 × 40.2 mm. The checked straight approach is 6.5 × 39.5 mm. Centers are at X −90.291 and −43.430, Y −42.321 mm. The floor is 6 mm above the desk. Lift and support the powered-off body to reach the ports. Provide extra clearance for any accessory projecting below the feet.
* Retain the M3 × 8 screws, now at X −83 and −50.5, Y −46 mm. Do not mix old and new tray or pan. Disconnect underside accessories before pulling the carrier.
* Both sockets can be reached with the controller fitted. The apertures admit narrow mating assemblies only. A complete media shield will not pass. Use the [official UNO Q pinout](https://docs.arduino.cc/resources/datasheets/ABX00162-datasheet.pdf) and verify pin 1 on real hardware before designing a breakout. The solid socket models omit contact cavities.

## Removable five-conductor section

![Five orange leads and four blue routing envelopes](p4-profile.png)

1. Obtain two [Adafruit 5413 straight five-contact pairs](https://www.adafruit.com/product/5413), five flexible insulated conductors up to the modeled 1.12 mm OD and four M3 × 8 button heads. The two fixed halves use pads. The two moving halves use pins. Keep the polarity of the magnetic pairs matched and mark one edge of each pair before termination. Leave the five circuits unassigned until pinned and verified. No supply or motor load has been allocated.
2. Tap the dock base pilots M3 × 0.5. Mount BaseDock through the pan from below and HeadDock through the two pads on the bonnet floor. Check the support clears the rear mechanism. The nominal screw geometry represents the thread core.
3. Feed each end through its printed grip before terminating. Wire straight through in physical left-to-right order with both loose pin halves facing the same direction. Each modeled centerline between solder ends is 155.91 mm. Allow extra for stripping and termination before trimming. Use a small amount of nonconductive flexible adhesive on the housing walls to retain the loose slip-fit bodies and support the insulated leads. Keep contacts, springs and solder cups clear. Verify polarity, retention and continuity unpowered. The CAD shows initial pin contact, without spring compression.
4. With the head supported upright, feed the upper grip through the lid and the 23.6 × 8.6 mm bonnet opening. Seat both ends. The moving section forms a U with 17 mm centerline radius, on the right rear of the five-bar. Keep it clear of the elbow and yaw hub. To remove, expose the dock, support the head, separate by the grips and withdraw the upper end vertically. Verify actual hand access before final closure.
5. The fixed-side solder tails are accessible for pigtails. Board-side electronics, pin mapping, pigtails and a powered end-to-end link remain outside the installed moving section. Check that cable forces cannot unseat either plug before powering an actuator.

## Media space and printing

The blue channels are clearance allocations through the neck. Each spans about 180 mm between the torso comb and head interior with a 21 mm return radius. Video, touch, camera and audio use 4.4, 3.2, 4.0 and 3.0 mm diameter envelopes respectively. The split comb is a floating organizer. Lace the two halves through the end slots. Neither a camera ribbon nor a terminated HDMI plug is represented by a round channel. Check cable type, mating plugs, exit directions, bend limits, shielding and yaw twist before using those paths. No high-speed signal goes through the magnetic connectors.

Use supplied orientations and 100% scale. The 0.4 mm nozzle, 0.2 mm layer, five-wall, 40% gyroid geometry check used supports on Bonnet only. Inspect slicer bridges, bore dimensions and support removal on the actual printer profile. Verify the small docks and grips before committing to the large shell. The ZIP contains only the nine changed/additional parts and these instructions.

Run FreeCADCmd tools/p4-harness-check.FCMacro from the repository root. Require PASS loom after all three configurations. The script tests the original obstruction, clear approach, initial contact, wire lengths, a deliberately blocked removal path and installed geometry. These checks cannot show dynamic cable behavior, fatigue, electrical performance or printed strength.
