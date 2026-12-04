from panel.layout.gridstack import GridStack
from panel.pane import Markdown


def _grid():
    gstack = GridStack(ncols=4, nrows=2)
    gstack[0, 0:2] = Markdown('a')
    gstack[0, 2:4] = Markdown('b')
    gstack[1, 0:2] = Markdown('c')
    gstack[1, 2:4] = Markdown('d')
    return gstack


def _state(gstack, cells):
    return [
        {'id': str(id(obj)), 'y0': y0, 'x0': x0, 'y1': y1, 'x1': x1}
        for obj, (y0, x0, y1, x1) in zip(gstack.objects.values(), cells)
    ]


def test_gridstack_state_moves_objects():
    gstack = _grid()
    objects = list(gstack.objects.values())
    cells = [(0, 2, 1, 4), (0, 0, 1, 2), (1, 0, 2, 2), (1, 2, 2, 4)]

    gstack.state = _state(gstack, cells)

    assert dict(gstack.objects) == dict(zip(cells, objects))


def test_gridstack_state_with_overlapping_cells_keeps_objects():
    # What gridstack.js reported for a grid rendered at 768 px or less
    gstack = _grid()
    layout = dict(gstack.objects)

    gstack.state = _state(gstack, [(0, 0, 4, 1), (4, 0, 8, 1), (4, 0, 8, 1), (4, 0, 8, 1)])

    assert dict(gstack.objects) == layout


def test_gridstack_state_with_unknown_object_keeps_objects():
    gstack = _grid()
    layout = dict(gstack.objects)
    state = _state(gstack, list(layout))
    state[0]['id'] = 'removed'

    gstack.state = state

    assert dict(gstack.objects) == layout


def test_gridstack_stale_state_keeps_added_object():
    gstack = _grid()
    state = _state(gstack, list(gstack.objects))
    gstack[0, 0] = added = Markdown('e')
    layout = dict(gstack.objects)

    gstack.state = state

    assert dict(gstack.objects) == layout
    assert added in gstack.objects.values()
