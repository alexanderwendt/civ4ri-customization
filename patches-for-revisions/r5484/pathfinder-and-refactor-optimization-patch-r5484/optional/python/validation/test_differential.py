"""Execute actual r5484/overlay functions with engine fakes; Python 2.4 compatible."""
import os
import sys
import unittest
from math import sqrt

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, '../baseline'))
NEW = os.path.abspath(os.path.join(HERE, '../overlay/Assets/Python'))
if '--baseline-candidate' in sys.argv:
    NEW = BASE
    sys.argv.remove('--baseline-candidate')
FILES = ['Components/Contrib/MonkeyTools.py', 'CvEventManager.py',
         'Components/BarbCiv.py', 'Components/SlaveryRebellion.py']

class Obj(object):
    def __init__(self, **kw):
        self.__dict__.update(kw)

def load(root, path, names, env):
    lines = open(os.path.join(root, path), 'rb').read().replace('\r\n', '\n').splitlines(True)
    for name in names:
        for start in range(len(lines)):
            if lines[start].lstrip().startswith('def ' + name + '('):
                break
        else:
            raise AssertionError('Function not found: ' + name)
        indent = len(lines[start]) - len(lines[start].lstrip())
        end = start + 1
        while end < len(lines):
            line = lines[end]
            if line.strip() and not line.lstrip().startswith('#'):
                if len(line) - len(line.lstrip()) <= indent:
                    break
            end += 1
        extracted = []
        prefix = lines[start][:indent]
        for line in lines[start:end]:
            if prefix and line.startswith(prefix): line = line[indent:]
            extracted.append(line)
        code = ''.join(extracted)
        exec compile(code, path + ':' + name, 'exec') in env
    return env

def enums():
    return dict(true=True, false=False,
        FeatureTypes=Obj(NO_FEATURE=-1), ColorTypes=lambda n: n,
        InterfaceMessageTypes=Obj(MESSAGE_TYPE_MINOR_EVENT=1, MESSAGE_TYPE_INFO=2),
        GameOptionTypes=Obj(GAMEOPTION_NO_AHEAD=1, GAMEOPTION_RAGING_BARBARIANS=2,
                            GAMEOPTION_NO_BARBARIANS=3),
        UnitTypes=Obj(NO_UNIT=-1), UnitAITypes=Obj(NO_UNITAI=-1, UNITAI_ATTACK=1, UNITAI_WORKER=2),
        DirectionTypes=Obj(NO_DIRECTION=-1))

def upgrade(root, allowed, count):
    calls = []
    def can(i, flag):
        calls.append((i, flag))
        return i in allowed
    env = enums()
    env['gc'] = Obj(getNumUnitInfos=lambda: count, getDefineINT=lambda name: 0)
    load(root, FILES[0], ['getPossibleUpgrades', 'checkAnyUpgrade'], env)
    result = env['checkAnyUpgrade'](Obj(canUpgrade=can))
    predicate_calls = calls[:]
    calls[:] = []
    full = env['getPossibleUpgrades'](Obj(canUpgrade=can))
    assert full == allowed
    assert calls == [(i, True) for i in range(count)]
    return result, predicate_calls

def upgrade_callbacks(root, flags, allowed):
    calls, trace, state = [], [], [12345]
    definitions = dict(zip(['USE_CAN_TRAIN_CALLBACK', 'USE_CANNOT_TRAIN_CALLBACK'], flags))
    def callback(name, unit):
        state[0] = (state[0] * 1103515245 + 12345) % 2147483648
        trace.append(('callback', name, unit))
        trace.append(('rng', 100, name, state[0] % 100))
        trace.append(('event', name, unit, state[0]))
    def can(unit, visible):
        calls.append((unit, visible))
        if definitions['USE_CAN_TRAIN_CALLBACK']: callback('canTrain', unit)
        if definitions['USE_CANNOT_TRAIN_CALLBACK']: callback('cannotTrain', unit)
        return unit in allowed
    env = enums()
    env['gc'] = Obj(getNumUnitInfos=lambda: 8, getDefineINT=lambda name: definitions[name])
    load(root, FILES[0], ['getPossibleUpgrades', 'checkAnyUpgrade'], env)
    result = env['checkAnyUpgrade'](Obj(canUpgrade=can))
    return result, calls, trace, state[0]

CULT_NAMES = [('iImpWheatCultivation', 'iWheat'), ('iImpCornCultivation', 'iCorn'),
    ('iImpRiceCultivation', 'iRice'), ('iImpPotatoCultivation', 'iPotato'),
    ('iImpGrapeCultivationFrance', 'iWine'), ('iImpSpiceCultivationDravida', 'iSpices'),
    ('iImpCoffeeCultivationEthiopia', 'iCoffee'), ('iImpDyeCultivationCarthage', 'iDye')]

def cultivation(root, ids, disabled, empty=False):
    trace, reads = [], []
    values = {}
    for i in range(8):
        values[CULT_NAMES[i][0]] = ids[i]
        values[CULT_NAMES[i][1]] = i + 100
    class Constants(object):
        def __getattr__(self, name):
            reads.append(name)
            return values[name]
    class Plot(object):
        def __init__(self, x, y, imp, owner):
            self.x, self.y, self.imp, self.owner = x, y, imp, owner
            self.bonus, self.feature = -1, 7
        def getImprovementType(self): return self.imp
        def getOwner(self): return self.owner
        def setBonusType(self, v):
            self.bonus = v
            trace.append(('bonus', self.x, self.y, v))
        def setImprovementType(self, v):
            self.imp = v
            trace.append(('improvement', self.x, self.y, v))
        def setFeatureType(self, v, n):
            self.feature = v
            trace.append(('feature', self.x, self.y, v, n))
    plots = []
    for i in range(12):
        owner = 0
        if i == 9: owner = -1
        if i == 10: owner = 1
        imp = ids[i % 8]
        if i == 11: imp = 999
        if empty: imp = -1
        plots.append(Plot(i // 3, i % 3, imp, owner))
    def rng(n, label):
        value = (len(trace) * 17) % n
        trace.append(('rng', n, label, value))
        return value
    def info(i): return Obj(getTextKey=lambda: 'key%d' % i, getButton=lambda: 'button%d' % i)
    game = Obj(getSorenRandNum=rng, getActivePlayer=lambda: 0, isOption=lambda opt: disabled)
    env = enums()
    env.update(gc=Obj(getMap=lambda: Obj(getGridWidth=lambda: 4, getGridHeight=lambda: 3,
        plot=lambda x,y: plots[x*3+y]), getGame=lambda: game, getBonusInfo=info, getImprovementInfo=info),
        con=Constants(), CvTopCivs=Obj(CvTopCivs=lambda: Obj(turnChecker=lambda t: trace.append(('top', t)))),
        AheadOfTime=Obj(AheadOfTime=lambda: Obj(checkAhead=lambda: trace.append(('ahead',)))),
        CyInterface=lambda: Obj(addMessage=lambda *args: trace.append(('message', args))),
        CyTranslator=lambda: Obj(getText=lambda *args: args))
    load(root, FILES[1], ['onBeginGameTurn'], env)
    env['onBeginGameTurn'](None, [123])
    state = [(p.imp, p.bonus, p.feature) for p in plots]
    return trace, state, len(reads)

def barb(root, coords, radius, wrap, roll):
    trace, work, capture = [], {'eq': 0, 'distance': 0}, {}
    class City(object):
        def __init__(self, i, x, y, pop): self.i, self.x, self.y, self.pop = i, x, y, pop
        def getX(self): return self.x
        def getY(self): return self.y
        def getPopulation(self): return self.pop
        def GetCy(self): return self
        def area(self): return Obj(getCitiesPerPlayer=lambda p: 1)
        def __eq__(self, other):
            work['eq'] += 1
            return self is other
    cities = [City(i, *coords[i]) for i in range(len(coords))]
    def distance(x, y, a, b):
        work['distance'] += 1
        dx, dy = abs(x-a), abs(y-b)
        if wrap:
            dx, dy = min(dx, 30-dx), min(dy, 30-dy)
        return max(dx, dy) + min(dx, dy) // 2
    def rng(n, label):
        trace.append(('rng', n, label, roll))
        return roll
    game = Obj(countCivPlayersAlive=lambda: 2, countCivPlayersEverAlive=lambda: 2,
        getEstimateEndTurn=lambda: 700, getGameTurn=lambda: 150,
        getMaxTurns=lambda: 660, getCurrentEra=lambda: 2, getStartEra=lambda: 0,
        isOption=lambda opt: False, getSorenRandNum=rng)
    player = Obj(isAlive=lambda: False)
    env = enums()
    env.update(gc=Obj(getBARBARIAN_PLAYER=lambda: 9, getPlayer=lambda p: player,
        getWorldInfo=lambda s: Obj(getDefaultPlayers=lambda: 8),
        getMap=lambda: Obj(getWorldSize=lambda: 1), getMAX_PLAYERS=lambda: 2),
        CyGame=lambda: game, PyPlayer=lambda p: Obj(getNumCities=lambda: len(cities),
        getCityList=lambda: cities[:]), sqrt=sqrt, plotDistance=distance)
    load(root, FILES[2], ['checkBarb'], env)
    def getNewID():
        trace.append(('getNewID',))
        return -1
    owner = Obj(SETTLE_REMOTE=True, cityRadius=radius, LOG_DEBUG=False,
        iModifier=.25, newWorldChange=1000, newWorldMax=10, iRagingMultiplier=2,
        getNewID=getNewID)
    def tracer(frame, event, arg):
        if frame.f_code is env['checkBarb'].func_code and event == 'return':
            loc = frame.f_locals
            capture['tree'] = [[c.i for c in row] for row in loc.get('barbCityTree', [])]
            capture['selection'] = loc.get('maxListIdx')
            capture['population'] = loc.get('maxListPop')
        return tracer
    sys.settrace(tracer)
    try:
        env['checkBarb'](owner)
    finally:
        sys.settrace(None)
    return trace, capture, work

def slavery(root, classes, slave_id, barbarian, human, civic, anarchy, replacement, roll, techs=()):
    trace, work, live = [], {'snapshots': 0, 'enumerated': 0, 'count': 0}, []
    class Unit(object):
        def __init__(self, i, cls): self.i, self.cls = i, cls
        def getUnitClassType(self): return self.cls
        def getX(self): return self.i
        def getY(self): return 2
        def kill(self, delay, player):
            trace.append(('kill', self.i, delay, player))
            live.remove(self)
    live.extend([Unit(i, classes[i]) for i in range(len(classes))])
    def units():
        work['snapshots'] += 1
        work['enumerated'] += len(live)
        return live[:]
    def count(cls):
        assert cls >= 0
        work['count'] += 1
        return len([u for u in live if u.cls == cls])
    def spawn(*args):
        trace.append(('spawn', args))
        live.append(Unit(100 + len(live), 99))
    def rng(n, label):
        value = roll % n
        trace.append(('rng', n, label, value))
        return value
    def info(name):
        if name == 'UNITCLASS_SLAVE': return slave_id
        if name.startswith('UNIT_'): return replacement
        tech_names = ['TECH_WEAPON_SMITHING', 'TECH_PEASANT_SERVITUDE',
            'TECH_FLINTLOCK_MUSKET', 'TECH_ADMINISTRATION', 'TECH_MASS_CONSCRIPTION',
            'TECH_GLOBALIZATION', 'TECH_ROCKET_PROJECTILE']
        if name in tech_names: return tech_names.index(name) + 10
        return 7
    player = Obj(isCivic=lambda n: civic, isAnarchy=lambda: anarchy,
        isBarbarian=lambda: barbarian, isHuman=lambda: human,
        getUnitClassCount=count, getCivilizationType=lambda: 0, getTeam=lambda: 0,
        initUnit=spawn)
    for name in ['African', 'Asian', 'European', 'Indian', 'Mid', 'Newworld', 'Slavic']:
        setattr(player, 'getSlave' + name, lambda: 0)
    env = enums()
    env.update(gc=Obj(getPlayer=lambda p: player, getInfoTypeForString=info,
        getCivilizationInfo=lambda c: Obj(getCivilizationUnits=lambda cls: replacement),
        getTeam=lambda t: Obj(isHasTech=lambda tech: tech in techs),
        getGame=lambda: Obj(getSorenRandNum=rng), getEVENT_MESSAGE_TIME=lambda: 10,
        getUnitInfo=lambda u: Obj(getButton=lambda: 'unit-button')),
        PyPlayer=lambda p: Obj(getUnitList=units), localText=Obj(getText=lambda *args: args),
        CyInterface=lambda: Obj(addMessage=lambda *args: trace.append(('message', args))))
    load(root, FILES[3], ['selectSlaveRebel', 'selectWorker', 'onEndPlayerTurn'], env)
    env['onEndPlayerTurn']([123, 0])
    return trace, [(u.i, u.cls) for u in live], work

class Differential(unittest.TestCase):
    def test_upgrade_callbacks(self):
        for flags in [(0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, -1)]:
            for allowed in [[], [0], [0, 3, 7]]:
                old = upgrade_callbacks(BASE, flags, allowed)
                new = upgrade_callbacks(NEW, flags, allowed)
                self.assertEqual(old[0], new[0])
                if flags != (0, 0):
                    # Later candidates must still invoke callbacks after first successful upgrade.
                    self.assertEqual(old, new)
                    self.assert_(len(new[2]) >= 24)
                    self.assertEqual(new[1], [(i, True) for i in range(8)])
                else:
                    self.assertEqual(old[2:], new[2:])
                    expected = 8
                    if allowed: expected = 1
                    self.assertEqual(new[1], old[1][:expected])
                print 'upgrade callbacks', flags, allowed, 'probes', len(old[1]), '->', len(new[1]), 'trace events', len(new[2])

    def test_upgrade(self):
        for allowed in [[], [0], [4], [7], range(8)]:
            old, new = upgrade(BASE, allowed, 8), upgrade(NEW, allowed, 8)
            self.assertEqual(old[0], new[0])
            expected = 8
            if allowed: expected = allowed[0] + 1
            self.assertEqual(new[1], old[1][:expected])
            print 'upgrade', allowed, 'native calls', len(old[1]), '->', len(new[1])
        self.assertEqual(upgrade(BASE, [], 0), upgrade(NEW, [], 0))

    def test_cultivation(self):
        for ids in [range(8), [0, 0, 2, 3, 4, 5, 6, 7], [-1, 1, 2, 3, 4, 5, 6, 7]]:
            for disabled in [False, True]:
                for empty in [False, True]:
                    old = cultivation(BASE, ids, disabled, empty)
                    new = cultivation(NEW, ids, disabled, empty)
                    self.assertEqual(old[:2], new[:2])
                    self.assertEqual(new[2], 16)
                    if not empty: self.assert_(new[2] < old[2])
                    print 'cultivation', ids, disabled, empty, 'constant reads', old[2], '->', new[2], 'events', len(new[0])

    def test_barb(self):
        fixtures = [('dense', [(x, 0, x+1) for x in range(8)], 15, False),
            ('isolated', [(0, 0, 2), (10, 10, 2), (20, 20, 2)], 3, False),
            ('ties', [(0, 0, 5), (2, 0, 5), (4, 0, 5)], 3, False),
            ('wrapped', [(0, 0, 5), (29, 0, 3), (15, 0, 8)], 3, True),
            ('single', [(0, 0, 1)], 3, False), ('empty', [], 3, False)]
        for name, coords, radius, wrap in fixtures:
            for roll in [0, 998]:
                old = barb(BASE, coords, radius, wrap, roll)
                new = barb(NEW, coords, radius, wrap, roll)
                self.assertEqual(old[:2], new[:2])
                self.assertEqual(old[2]['distance'], new[2]['distance'])
                self.assertEqual(new[2]['eq'], 0)
                if len(coords) > 1: self.assert_(old[2]['eq'] > 0)
                print 'barb', name, roll, 'work', old[2], '->', new[2], 'neighborhoods', new[1]

    def test_slavery(self):
        cases = [([], 5), ([9]*20, 5), ([5, 9, 5, 5], 5), ([9, -1], -1), ([], -1)]
        total = 0
        for classes, slave_id in cases:
            for barbarian, human in [(True, False), (False, False), (False, True)]:
                for civic, anarchy in [(False, False), (True, False), (False, True)]:
                    for replacement in [-1, 77]:
                        for roll in [0, 49, 50, 249]:
                            args = (classes, slave_id, barbarian, human, civic, anarchy, replacement, roll)
                            old, new = slavery(BASE, *args), slavery(NEW, *args)
                            self.assertEqual(old[:2], new[:2])
                            skip = not civic and not anarchy and slave_id >= 0 and slave_id not in classes
                            if skip:
                                self.assertEqual(old[2]['snapshots'], 1)
                                self.assertEqual(new[2]['snapshots'], 0)
                            else:
                                self.assertEqual(old[2]['snapshots'], new[2]['snapshots'])
                            total += 1
        old = slavery(BASE, [9]*20, 5, False, True, False, False, 77, 0)
        new = slavery(NEW, [9]*20, 5, False, True, False, False, 77, 0)
        print 'slavery', total, 'fixtures; zero-slave work', old[2], '->', new[2]

    def test_legacy_compile(self):
        self.assertEqual(sys.version_info[:2], (2, 4))
        for root in [BASE, NEW]:
            for path in FILES:
                source = open(os.path.join(root, path), 'rb').read().replace('\r\n', '\n')
                compile(source, path, 'exec')
        print 'All eight complete files compile under', sys.version

    def test_barbarian_selector_techs(self):
        for techs in [(), (10,), (11,), (12,), (12, 13), (14,)]:
            for classes in [[], [9]*20, [5, 9, 5]]:
                args = (classes, 5, True, False, False, False, 77, 0, techs)
                self.assertEqual(slavery(BASE, *args)[:2], slavery(NEW, *args)[:2])
        print 'barbarian selector: 18 fixtures across six tech sets; actual selector executed'

if __name__ == '__main__':
    unittest.main()
