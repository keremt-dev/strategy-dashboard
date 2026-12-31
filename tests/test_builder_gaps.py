"""Gantt, bubble, combo axes, chart limits and thresholds, keep_only and add_to_library: spec checks and what is sent."""
import copy
import unittest

from sdc.build import Builder
from sdc.constants import METRIC_NAMES, ZONE
from sdc.spec import SpecError, check_structure
from sdc.transport import StrategyError
from tests.test_build import FakeConn, acts

KPI = {'id': 'k', 'type': 'kpi_card', 'metric': 'Net Flows', 'box': [0, 0, 100, 10]}
A = {n: f'A{i:031d}' for i, n in enumerate(['Year Month', 'Product Line', 'Product Type', 'State Code'])}
M = {n: f'M{i:031d}' for i, n in enumerate(['Premium Amount', 'Face Amount', 'Gross Deposits', 'Net Flows'])}
GANTT = {'id': 'g', 'type': 'gantt', 'row': 'Product Line', 'start': 'Year Month', 'end': 'State Code',
         'status': 'Product Type', 'colors': {'Run': '#5E35B1', 'Wait': '#A5A5A5'}, 'box': [0, 10, 100, 90]}
BAR = {'id': 'b', 'type': 'chart', 'vis': 'hbar', 'zones': {'yAxis': 'Product Line', 'xAxis': 'Net Flows'},
       'box': [0, 10, 100, 90]}
COMBO = {'id': 'c', 'type': 'chart', 'vis': 'combo', 'zones': {'xAxis': 'Year Month', 'yAxis': ['Net Flows', 'Face Amount']},
         'lines': ['Face Amount'], 'right_axis': ['Face Amount'], 'box': [0, 10, 100, 90]}


def spec(*items, **top):
    return {'name': 'x', 'dataset': {'id': 'D' * 32, 'name': 'd'}, 'auto_summary': False,
            'pages': [{'id': 'p', 'items': [copy.deepcopy(KPI), *copy.deepcopy(items)]}], **top}


def build(sp, conn=None):
    conn = conn or FakeConn()
    b = Builder(conn, sp, log=lambda *_: None)
    r = b.run(verify=False)
    return conn, b, r


def zone_units(conn, key):
    return [u for a in acts(conn) if a.get('keyContext') == key for u in a['actions'] if u.get('act') == 'addDropZoneUnit']


def widget_xml(conn, key):
    return ''.join(a['format'].get('FormattingWidget', {}).get('WidgetProps', '') for a in acts(conn)
                   if a.get('act') == 'format' and a.get('unitKey') == key)


class Checks(unittest.TestCase):
    def bad(self, item, text):
        p = check_structure(spec(item))
        self.assertTrue(any(text in x for x in p), p)

    def test_valid(self):
        self.assertEqual(check_structure(spec(GANTT, {**BAR, 'box': [0, 0, 5, 5]}, COMBO, add_to_library=True)), [])

    def test_gantt(self):
        self.bad({**GANTT, 'row': None}, '"row"')
        self.bad({**GANTT, 'status': None}, 'status')
        self.bad({**GANTT, 'hours': '9-25'}, 'hours')
        self.bad({**GANTT, 'hours': '17-9'}, 'hours')
        self.bad({**GANTT, 'zoom': 'eons'}, 'zoom')
        self.bad({**GANTT, 'colors': {'Run': 'purple'}}, 'colors')

    def test_chart_extras(self):
        self.bad({**BAR, 'limit': {'metric': 'Net Flows', 'value': 'ten'}}, 'limit')
        self.bad({**BAR, 'thresholds': [{'on': 'Net Flows', 'bands': [{'color': '#FF0000'}]}]}, 'threshold')
        self.bad({**BAR, 'series_color': '#000000', 'thresholds': [
            {'on': 'Net Flows', 'bands': [{'color': '#FF0000', 'flr': 5}]}]}, 'Color By')
        self.bad({**BAR, 'lines': ['Net Flows']}, 'combo')
        self.bad({**COMBO, 'lines': ['Premium Amount']}, 'yAxis')
        self.bad({**BAR, 'keep_only': {'Product Line': 'Life'}}, 'keep_only')

    def test_unknown_names(self):
        with self.assertRaises(SpecError):
            build(spec({**GANTT, 'end': 'No Such Field'}))
        with self.assertRaises(SpecError):
            build(spec({**BAR, 'limit': {'metric': 'No Such Metric', 'value': 5}}))


class Sent(unittest.TestCase):
    def test_gantt(self):
        conn, b, _ = build(spec(GANTT))
        key = b.keys['g']['key']
        self.assertEqual([(u['zoneId'], u['unitId']) for u in zone_units(conn, key)],
                         [(3, A['Product Line']), (4, A['Year Month']), (6, A['State Code']), (8, A['Product Type'])])
        self.assertTrue(any(a.get('format', {}).get('FormattingIncrementalFetch') == {'EnableIFOnGrid': 0}
                            for a in acts(conn) if a.get('unitKey') == key))
        xml = widget_xml(conn, key)
        self.assertIn('<workingHours value="0-24">', xml)
        self.assertIn('#5E35B1', xml)
        self.assertIn(f'{A["Product Type"]}:Wait', xml)

    def test_combo_right_axis(self):
        conn, b, _ = build(spec(COMBO))
        key = b.keys['c']['key']
        units = zone_units(conn, key)
        self.assertEqual({u['unitId']: u['ax'] for u in units if u['zoneId'] == ZONE['yAxis']},
                         {M['Net Flows']: 0, M['Face Amount']: 1})
        self.assertEqual({u['zoneId'] for u in units if u['unitId'] == METRIC_NAMES}, {ZONE['rows'], ZONE['colorBy']})
        self.assertIn(f"'@pLd{M['Face Amount']}':2", widget_xml(conn, key).replace('&#39;', "'").replace('&apos;', "'"))

    def test_chart_limit_and_threshold(self):
        conn, b, _ = build(spec({**BAR, 'limit': {'metric': 'Face Amount', 'value': 10}, 'thresholds': [
            {'on': 'Net Flows', 'bands': [{'color': '#FF0000', 'flr': 5}]}]}))
        key = b.keys['b']['key']
        self.assertIn((ZONE['colorBy'], M['Net Flows']), [(u['zoneId'], u['unitId']) for u in zone_units(conn, key)])
        self.assertEqual(len([a for a in acts(conn) if a.get('act') == 'saveViewFilterLimit' and a['nodeKey'] == key]), 1)
        self.assertTrue(any(u.get('act') == 'threshold' for a in acts(conn) if a.get('keyContext') == key
                            for u in a.get('actions', [])))

    def test_bubble_color_is_also_on_break_by(self):
        conn, b, _ = build(spec({'id': 'u', 'type': 'bubble', 'x': 'Net Flows', 'y': 'Face Amount',
                                 'break_by': ['State Code'], 'color_by': 'Product Line', 'box': [0, 10, 100, 90]}))
        units = zone_units(conn, b.keys['u']['key'])
        self.assertEqual([u['unitId'] for u in units if u['zoneId'] == ZONE['breakBy']], [A['State Code'], A['Product Line']])
        self.assertEqual([u['unitId'] for u in units if u['zoneId'] == ZONE['colorBy']], [A['Product Line']])

    def test_targets(self):
        grid = {'id': 'g', 'type': 'grid', 'rows': ['State Code'], 'metrics': ['Net Flows'], 'filter_targets': ['b'],
                'highlight_targets': ['k'], 'box': [0, 0, 9, 9]}
        conn, b, _ = build(spec({**BAR, 'filter_targets': ['k', 'g']}, grid, {**COMBO, 'highlight_targets': ['b']}))
        K = b.keys
        bar, table, combo = [a for a in acts(conn) if a['act'] == 'setVisAsFilter']
        self.assertEqual((bar['sourceKey'], bar['targetKeys']), (K['b']['key'], [K['k']['key'], K['g']['key']]))
        self.assertEqual(bar['fosKeys'], bar['targetKeys'])
        self.assertEqual(len(bar['CGBKeys']), 2)                       # one per filtered target
        self.assertEqual(table['sourceKey'], K['g']['grid'])           # inner grid as source, container as target
        self.assertEqual((table['targetKeys'], table['fosKeys']), ([K['k']['key'], K['b']['key']], [K['b']['key']]))
        self.assertEqual(len(table['CGBKeys']), 1)
        self.assertEqual((combo['fos'], combo['CGBKeys'], 'controlKey' in combo), (False, [], False))
        new = [k for a in (bar, table) for k in (a['controlKey'], *(c[0] for c in a['CGBKeys']))]
        self.assertEqual(len(set(new)), 5)
        self.assertFalse(set(new) & {x for v in K.values() for x in v.values()})

    def test_target_page(self):
        text = {'id': 't', 'type': 'text', 'text': 'x', 'box': [0, 0, 5, 5]}
        conn, b, _ = build(spec({**BAR, 'filter_targets': 'page', 'highlight_targets': ['c']}, COMBO, GANTT, text))
        a, = [a for a in acts(conn) if a['act'] == 'setVisAsFilter']
        self.assertEqual(a['fosKeys'], [b.keys['k']['key']])     # not itself, the highlighted one, a gantt or a text
        self.assertEqual(a['targetKeys'], [b.keys['c']['key'], b.keys['k']['key']])

    def test_iconic_kpi_target(self):
        icon = {'id': 'i', 'type': 'iconic_kpi', 'metric': 'Face Amount', 'box': [0, 0, 5, 5]}
        conn, b, _ = build(spec({**BAR, 'filter_targets': 'page'}, icon))
        a, = [a for a in acts(conn) if a['act'] == 'setVisAsFilter']
        self.assertEqual(a['fosKeys'], [b.keys['k']['key'], b.keys['i']['key']])

    def test_target_checks(self):
        self.bad = lambda item, text: self.assertIn(text, ' '.join(check_structure(spec(item))))
        self.bad({**BAR, 'filter_targets': ['b']}, 'itself')
        self.bad({**BAR, 'filter_targets': ['nope']}, 'same page')
        self.bad({**BAR, 'filter_targets': ['k'], 'highlight_targets': ['k']}, 'twice')
        self.bad({**GANTT, 'filter_targets': ['k']}, 'only works on')
        self.bad({**BAR, 'not_null': 'Net Flows'}, 'not_null')
        grid = {'id': 'g', 'type': 'grid', 'rows': ['State Code'], 'metrics': ['Net Flows'], 'box': [0, 0, 9, 9]}
        self.bad({**grid, 'totals': True}, 'totals')
        self.bad({**grid, 'column_widths': {'Face Amount': 10}}, 'column_widths')
        self.bad({**grid, 'columns': ['Year Month'], 'column_widths': {'Net Flows': 10}}, 'columns')

    def test_grid_totals_and_widths(self):
        grid = {'id': 'g', 'type': 'grid', 'rows': ['State Code', 'Product Line'], 'metrics': ['Net Flows'],
                'sort': {'metric': 'Net Flows'}, 'totals': 'bottom', 'column_widths': {'State Code': 20, 'Net Flows': 30},
                'box': [0, 0, 9, 9]}
        for sub, n in ((False, 1), (True, 2)):
            conn, b, _ = build(spec({**grid, 'subtotals': sub}))
            tpl = [u for a in acts(conn) if a.get('keyContext') == b.keys['g']['grid'] for u in a.get('actions', [])]
            self.assertEqual([u['unitId'] for u in tpl if u['act'] == 'showTotals'],
                             [A['State Code'], A['Product Line']][:n])
            move = next(u for u in tpl if u['act'] == 'moveSubTotal')
            self.assertEqual(move['subTotalsPos'], [3, 0])
            self.assertIn(M['Net Flows'], move['sorts'][0][0]['key'])
        rf = [a for a in acts(conn) if a['act'] == 'setGridPropsRMs'][-1]
        self.assertEqual([m['value'] for m in rf['rfMaps']], [A['State Code'], M['Net Flows'], b.keys['g']['grid']])
        v = [a for a in acts(conn) if a['act'] == 'setProperty' and a.get('nodeKey') == b.keys['g']['key']][-1]['v']
        for m in rf['rfMaps']:
            self.assertIn(m['key'], v)

    def test_not_null(self):
        def limits(**kw):
            conn = build(spec({**BAR, 'not_null': ['Face Amount'], **kw}))[0]
            return [a['limitExp'] for a in acts(conn) if a['act'] == 'saveViewFilterLimit']
        self.assertEqual(len(limits()), 1)
        both, = limits(limit={'metric': 'Net Flows', 'value': 5})      # one expression: a second would replace the first
        self.assertIn('fn="55"', both)
        self.assertIn('fn="11"', both)

    def test_no_data_message(self):
        conn = build(spec(BAR, no_data_message='Nothing here'))[0]
        self.assertEqual([a['fieldValue'] for a in acts(conn) if a['act'] == 'editField'], ['Nothing here'])

    def test_library(self):
        class Conn(FakeConn):
            def api(self, method, path, body=None):
                r = super().api(method, path, body)
                return {'id': 'ME'} if path == '/sessions/userInfo' else r
        conn, _, r = build(spec(BAR, add_to_library=True), Conn())
        self.assertIn(('POST', '/library', {'id': 'SAVED', 'recipients': [{'id': 'ME'}]}), conn.apis)
        self.assertTrue(r['report'][-1][2])
        self.assertFalse(any(p == '/library' for _, p, _ in build(spec(BAR))[0].apis))   # off unless asked

    def test_library_failure_keeps_the_dashboard(self):
        class Conn(FakeConn):
            def api(self, method, path, body=None):
                if path == '/library':
                    raise StrategyError('no privilege')
                return {'id': 'ME'} if path == '/sessions/userInfo' else super().api(method, path, body)
        _, _, r = build(spec(BAR, add_to_library=True), Conn())
        self.assertEqual(r['id'], 'SAVED')
        self.assertFalse(r['report'][-1][2])


if __name__ == '__main__':
    unittest.main()
