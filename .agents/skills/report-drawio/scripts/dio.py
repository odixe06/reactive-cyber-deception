"""Tiny helper that writes draw.io (mxGraphModel) XML with absolute coordinates."""
from html import escape

ICON = {
    "server": "shape=mxgraph.networks.virtual_server;fillColor=#036897;strokeColor=#ffffff;",
    "honey": "shape=mxgraph.networks.virtual_server;fillColor=#D9822B;strokeColor=#ffffff;",
    "pc": "shape=mxgraph.networks.pc;fillColor=#036897;strokeColor=#ffffff;",
    "attacker": "shape=mxgraph.networks.pc;fillColor=#C0392B;strokeColor=#ffffff;",
    "switch": "shape=mxgraph.cisco19.rect;prIcon=l2_switch;fillColor=#FAFAFA;strokeColor=#005073;",
    "controller": "shape=mxgraph.cisco19.rect;prIcon=router;fillColor=#FAFAFA;strokeColor=#005073;",
    "ids": "shape=mxgraph.cisco19.rect;prIcon=ips_ids;fillColor=#FAFAFA;strokeColor=#005073;",
    "db": "shape=mxgraph.networks.storage;fillColor=#036897;strokeColor=#ffffff;",
    "doc": "shape=mxgraph.basic.document;fillColor=#FFFFFF;strokeColor=#36454F;strokeWidth=2;",
}
GREEN, BLUE, ORANGE, RED, BLACK, GREY = "#2E9D3A", "#1F5FD1", "#E08A00", "#D62728", "#222222", "#6B7280"


class D:
    def __init__(self):
        self.cells, self.n = [], 0

    def _id(self):
        self.n += 1
        return f"c{self.n}"

    def icon(self, kind, x, y, w, h, label="", pos="bottom", size=14, bold=False):
        lp = {"bottom": "verticalLabelPosition=bottom;verticalAlign=top;labelPosition=center;align=center;",
              "right": "labelPosition=right;verticalLabelPosition=middle;align=left;verticalAlign=middle;spacingLeft=6;",
              "left": "labelPosition=left;verticalLabelPosition=middle;align=right;verticalAlign=middle;spacingRight=6;",
              "top": "verticalLabelPosition=top;verticalAlign=bottom;labelPosition=center;align=center;"}[pos]
        st = f"{ICON[kind]}{lp}html=1;fontSize={size};fontColor=#111111;{'fontStyle=1;' if bold else ''}"
        self._v(label, st, x, y, w, h)

    def box(self, x, y, w, h, label, fill="#FFFFFF", stroke="#36454F", size=14, bold=False, rounded=True,
            dashed=False, valign="middle", align="center", sw=1.5, color="#111111", opacity=None):
        st = (f"rounded={1 if rounded else 0};arcSize=8;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
              f"strokeWidth={sw};fontSize={size};fontColor={color};verticalAlign={valign};align={align};"
              f"{'fontStyle=1;' if bold else ''}{'dashed=1;dashPattern=8 6;' if dashed else ''}"
              f"{f'opacity={opacity};' if opacity else ''}spacing=6;")
        self._v(label, st, x, y, w, h)

    def text(self, x, y, w, h, label, size=13, bold=False, color="#111111", align="center", italic=False, bg=None):
        st = (f"text;html=1;whiteSpace=wrap;fontSize={size};fontColor={color};align={align};verticalAlign=middle;"
              f"{'fontStyle=1;' if bold else ('fontStyle=2;' if italic else '')}"
              f"{f'labelBackgroundColor={bg};' if bg else ''}")
        self._v(label, st, x, y, w, h)

    def circle(self, cx, cy, label, r=14, color=RED):
        st = f"ellipse;html=1;fillColor=#FFFFFF;strokeColor={color};strokeWidth=2;fontColor={color};fontSize=15;fontStyle=1;"
        self._v(label, st, cx - r, cy - r, 2 * r, 2 * r)

    def line(self, pts, color=BLACK, width=2, arrow="end", dashed=False, label=None, lpos=None, lsize=12):
        ea = "block" if arrow in ("end", "both") else "none"
        sa = "block" if arrow == "both" else "none"
        st = (f"html=1;endArrow={ea};startArrow={sa};endFill=1;startFill=1;endSize=7;startSize=7;"
              f"strokeColor={color};strokeWidth={width};rounded=0;{'dashed=1;dashPattern=6 4;' if dashed else ''}")
        (sx, sy), (tx, ty), mid = pts[0], pts[-1], pts[1:-1]
        arr = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in mid)
        waypoints = f'<Array as="points">{arr}</Array>' if mid else ""
        self.cells.append(
            f'<mxCell id="{self._id()}" style="{st}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{sx}" y="{sy}" as="sourcePoint"/><mxPoint x="{tx}" y="{ty}" as="targetPoint"/>'
            f'{waypoints}</mxGeometry></mxCell>')
        if label:
            lx, ly = lpos
            self.text(lx - 110, ly - 11, 220, 22, label, size=lsize, color=color if color != BLACK else "#111111",
                      bg="#FFFFFF")

    def legend(self, x, y, items, seg=150):
        for k, (lab, color) in enumerate(items):
            x0 = x + k * seg
            self.text(x0, y, seg - 10, 40, lab, size=13)
            self.line([(x0 + 10, y + 50), (x0 + seg - 20, y + 50)], color=color, width=2.5)

    def _v(self, label, st, x, y, w, h):
        self.cells.append(f'<mxCell id="{self._id()}" value="{escape(label)}" style="{st}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def save(self, path):
        body = "".join(self.cells)
        open(path, "w").write('<mxGraphModel adaptiveColors="none" background="#FFFFFF"><root><mxCell id="0"/>'
                              f'<mxCell id="1" parent="0"/>{body}</root></mxGraphModel>')
