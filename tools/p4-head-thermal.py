"""Panel51 U52 thermal limits and two-branch capacitance sensitivity. No hardware approval."""
import os
from pathlib import Path
import argparse
import runpy
import tempfile
import subprocess
import xml.etree.ElementTree as ET

fault = runpy.run_path(str(Path(__file__).with_name('p4-uhp-fault.py')))
p = fault['P52']
spec = p['PANEL_SPEC']
require = fault['ensure']


def thermal():
    # TI TPS25947 Rev C 6.3-6.5, 8.2.2.3. Rectangular Z limit is
    # sufficient for the ideal ramp, not a measured package impedance.
    for slow in (False, True):
        ms, _, _ = p['head_ramp'](47, slow)
        current = 1 + .0005652*5.1/(ms/1000)
        peak = current*5.1
        joules = peak*.5*ms/1000
        require(current < 3334*.90/(2670*1.01), 'LCD current limit')
        print('thermal',ms,'ms',peak,'W initial',peak/2,'W average',joules,'J')
        for initial in (25,60,85,105):
            print('initial C',initial,'required Z K/W at pulse end <=',(125-initial)/peak)
    print('1 A conduction proxy W',.045,'plus quiescent W',5.1*.000610)
    print('OPEN two-layer transient impedance, temperature, repeats and actual panel draw')


def network(uno_uf, module_uf, bulk_uf, esr, converter_only=False, efficiency=.9,*,compute_w=25.,vin_loop=0.,jspi=False):
    # Keep full screened 204 mOhm along BOTH paths, on top of switch losses.
    legs = spec['distribution_limits']()
    panel_tail = .204-spec['BUILD_FIXED']-.100-sum(legs['HeadPanel'][:2])
    require(panel_tail >= legs['HeadPanel'][2]-1e-10,'panel allocation')
    def add(deck,demand,factor,ready):
        # C801 on the input, C803 and C805 already in the parent circuit.
        # 0.50 V knee + 0.20 ohm combined F51/D51 slope are assumptions.
        # U51 input uses constant output power at 80% + 10 mA control.
        # Gigaohm paths define DC potential while rectifiers are off.
        # 90% is historically at the J206 input. Also stress the alternate
        # interpretation where the converter alone is 90% efficient.
        sense = 'qvin' if converter_only else 'remotehead'
        require(0 <= vin_loop < 1, 'invalid J207 loop resistance')
        node='remotehead'
        if vin_loop:
            node='vinpin'
            deck.append(f'Rj207 remotehead vinpin {vin_loop}')
        deck.extend(['Rref buck 0 1G','Rqr qvin 0 1G',f'C2631 {node} 0 100n',
                     f'Rmodule {node} qvin 0.001' if jspi else f'B2802 {node} qvin I=max(0,(v({node})-v(qvin)-.45)/.02)',
                     'C801 hin 0 100n',f'Rpanel splice j51 {panel_tail}',
                     'Vpanel j51 fused 0','Bblock fused buck I=max(0,(v(fused)-v(buck)-.50)/.20)',
                     f'Rbulk buck res {esr}', f'C51 res 0 {bulk_uf}u',
                     f'Bcompute qvin 0 I={compute_w/efficiency*factor}*{demand}/max(v({sense}),1)',
                     f'Bdisplay buck 0 I={factor}*{demand}*(.010+5.1*(1+{.0005652*5.1/(p["head_ramp"](47)[0]/1000)}*v(charging))/(.8*max(v(buck),1)))'])
        if uno_uf:
            deck.append(f'Cvin qvin 0 {uno_uf}u')
        if module_uf:
            deck.append(f'Cmodule buck 0 {module_uf}u')
    return add


def evaluate(folder,tag,params,step,*,source=None,compute_w=25.,stimulus=(4.95,0),vin_loop=0.,jspi=False):
    legs=spec['distribution_limits']()
    slack=.204-spec['BUILD_FIXED']-.100-sum(legs['HeadAudio'])
    v,issues=p['run'](folder,tag,step,vin=spec['UHP_LOW'] if source is None else source,pair=.204,servo=5.22,
        motor_v=fault['P54']['vout'](1),split=True,inlet_pair=spec['TRUNK_MOHM']/1000,
        stress_a=stimulus,head=p['head_ramp'](47)[1]*1.005,head_path='HeadAudio',
        aging=.100,screened=True,tail_extra=slack,lcd=(47,False,25),cap=1,
        network=network(*params,compute_w=compute_w,vin_loop=vin_loop,jspi=jspi))
    reserve=1000*(2970/(920*1.001)-v['h'])
    print(tag,step,'reserve mA',reserve,'parameters',params,flush=True)
    return v,issues,reserve


def check_nodes(values,pins,expected,groups):
    for ref,val in expected.items():
        require(values[ref]==val,(ref,values[ref],val))
    for net,group in groups.items():
        for pin in group.split():
            require(pins[pin]=='/'+net,(pin,pins[pin],net))
        # Do not silently accept a new discrete capacitor on a modeled rail.
        if net not in ('RETURN','H_RTN','VIN_RETURN'):
            caps={k for k,v in pins.items() if v=='/'+net and k.startswith('C')}
            require(caps=={k for k in group.split() if k.startswith('C')},(net,caps))
    print('verified',expected,groups)


def audit(folder):
    check_nodes(*p['netlist'](folder,'Startup51'),
        dict(C801='100n',C803='1u',C805='1u',C802='2n7 C0G',C804='3n9 C0G'),
        dict(H_VIN='C801.1 J801.2',H_MID='C803.1',H_OUT='C805.1 J802.2',
             H_DV='C802.1',H_RAMP='C804.1',H_RTN='C801.2 C802.2 C803.2 C804.2 C805.2 J802.1'))
    check_nodes(*p['netlist'](folder,'Panel51'),
        dict(C51='47u 35V aluminium',C52='1u 25V X7R',C53='47n C0G',C54='1u 25V X7R',
             R55='2670',U52='TPS259470LRPWR',D51='Vishay SS34'),
        dict(HF01_12V='F51.1 J51.2',FUSED='F51.2 D51.A',BUCK_IN='C51.+ D51.K U51.VIN',
             RAW5='U51.VOUT C52.1 U52.5',LCD5='U52.6 C54.1 J52.1',SLEW='C53.1 U52.7',
             RETURN='J51.1 C51.- C52.2 C53.2 C54.2 U52.8 J52.3',LIMIT='U52.9 R55.1'))
    path=p['POWER'].parent/'Head/OptionA/HeadAKeyed.kicad_sch'
    xml=folder/'head.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,path],
                   check=True,capture_output=True)
    pins={n.get('ref')+'.'+n.get('pin'):net.get('name')
          for net in ET.parse(xml).findall('./nets/net') for n in net.findall('node')}
    check_nodes({},pins,{},dict(HF01_12V='J206.2 J207.2',VIN_RETURN='J206.1 J207.1'))
    links={(r['from'],r['to']) for r in spec['rows'](p['POWER']/'Panel51/harness.csv')}
    for pair in [('J802.2','S51.common'),('J802.1','S52.common'),('S51.a','J206.2'),
                 ('S51.b','J51.2'),('S52.a','J206.1'),('S52.b','J51.1')]:
        require(pair in links,pair)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'head-thermal')
    base=parser.parse_args().out.expanduser().resolve()
    require(base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()),'private evidence directory required')
    base.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(dir=base))
    print(folder)
    audit(folder)
    thermal()
    # Recreate the original aggregate comparison, independent of the split model.
    for branch,losses in spec['distribution_limits']().items():
        for step in (2,1):
            v,issues=p['run'](folder,'original_'+branch,step,vin=spec['UHP_LOW'],
                pair=.204,servo=5.22,motor_v=fault['P54']['vout'](1),split=True,
                inlet_pair=spec['TRUNK_MOHM']/1000,stress_a=(4.95,0),
                head=p['head_ramp'](47)[1]*1.005,head_path=branch,aging=.100,
                screened=True,tail_extra=.204-spec['BUILD_FIXED']-.100-sum(losses),
                lcd=(47,False,25))
            reserve=1000*(2970/(920*1.001)-v['h'])
            require(not issues and reserve>=21.3358 and min(v['loaded_remote'],v['loaded_out'])>=10.8,
                    (branch,issues,reserve))
            print('matched aggregate',branch,step,'reserve mA',reserve)
    # Unknown module capacitance, hot ESR and effective biased values are
    # sensitivity cases, never measurements or guaranteed endpoints.
    cases={'external_only':(11.1,0,47,.05),'module10':(11.1,10,47,.05),
           'module47':(11.1,47,47,.05),'high':(13.32,100,56.4,.01),
           'eta935':(13.32,100,56.4,.01,True,.935),
           'eta936':(13.32,100,56.4,.01,True,.936),
           'low':(5.55,0,37.6,.25),'converter_only':(11.1,10,47,.05,True)}
    for tag,params in cases.items():
        samples=[]
        for step in (2,1):
            v,issues,reserve=evaluate(folder,tag,params,step)
            samples.append(v)
            if tag=='eta935':
                require(0<reserve<21.3358,'converter sensitivity missed')
                print('REJECT insufficient converter margin at 93.5 percent')
                continue
            if tag=='converter_only':
                require(reserve<0 and v['total']>12,'loss sensitivity missed')
                print('REJECT converter-only 90 percent efficiency interpretation')
                continue
            require(not issues and reserve>=21.3358 and
                    min(v['loaded_remote'],v['loaded_out'],v['j51'])>=10.8 and
                    v['buck']>=10.1 and v['split_v']>=11.88 and v['total']<12 and
                    v['m']<2970/(p['P51']['ILM']['m']*1.001) and
                    .5<v['panel_current']<1 and v['settled']>3,(tag,v,issues,reserve))
        fault['compare'](*samples,{'mid_time':2e-6,'gate_time':2e-6})
    print('PASS conditional capacitance sensitivity only. OPEN hardware and thermal limits.')


if __name__=='__main__':
    main()
