import math
import random
from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import NodePath, GeomNode, Geom, GeomVertexFormat, GeomVertexData, GeomVertexWriter, GeomTriangles, AmbientLight, DirectionalLight, Vec4, TextNode, LineSegs, CardMaker, Material, TransparencyAttrib, PointLight, Vec3
from direct.gui.DirectGui import DirectButton, DirectSlider, DirectLabel, DirectFrame, DGG
from direct.gui.OnscreenText import OnscreenText

# --- HELPER: Pipe Color Interpolation ---
def interpolate_pipe_color(current_temp, min_temp, max_temp):
    col_cold = (0.3, 0.3, 0.5) 
    col_hot = (0.9, 0.4, 0.1)  
    norm = max(0.0, min(1.0, (current_temp - min_temp) / (max_temp - min_temp)))
    r = col_cold[0] + norm * (col_hot[0] - col_cold[0])
    g = col_cold[1] + norm * (col_hot[1] - col_cold[1])
    b = col_cold[2] + norm * (col_hot[2] - col_cold[2])
    return (r, g, b, 1.0)

# --- 1. CAMERA ---
class CameraController:
    def __init__(self, base, target_pos=(0, 0, 0)):
        self.base = base
        self.target = target_pos
        self.distance = 20.0 
        self.pitch = -15.0 
        self.heading = 20.0
        self.last_mouse_x = 0; self.last_mouse_y = 0; self.mouse_btn_down = False
        self.base.disableMouse()
        self.base.accept("mouse3", self.set_mouse_down, [True])
        self.base.accept("mouse3-up", self.set_mouse_down, [False])
        self.base.accept("wheel_up", self.zoom, [-1])
        self.base.accept("wheel_down", self.zoom, [1])
        self.base.taskMgr.add(self.update_camera, "CameraTask")

    def set_mouse_down(self, status):
        self.mouse_btn_down = status
        if self.base.mouseWatcherNode.hasMouse():
            self.last_mouse_x = self.base.mouseWatcherNode.getMouseX()
            self.last_mouse_y = self.base.mouseWatcherNode.getMouseY()

    def zoom(self, direction):
        self.distance = max(10.0, min(50.0, self.distance + direction * 2.0))

    def update_camera(self, task):
        if self.mouse_btn_down and self.base.mouseWatcherNode.hasMouse():
            m_x = self.base.mouseWatcherNode.getMouseX()
            m_y = self.base.mouseWatcherNode.getMouseY()
            dx = m_x - self.last_mouse_x; dy = m_y - self.last_mouse_y
            self.heading -= dx * 50.0; self.pitch += dy * 30.0
            self.pitch = max(-89, min(-5, self.pitch))
            self.last_mouse_x = m_x; self.last_mouse_y = m_y
        rad_pitch = math.radians(self.pitch); rad_heading = math.radians(self.heading)
        x = self.distance * math.cos(rad_pitch) * math.sin(rad_heading)
        y = -self.distance * math.cos(rad_pitch) * math.cos(rad_heading)
        z = self.distance * math.sin(rad_pitch)
        self.base.camera.setPos(x, y, -z + self.target[2])
        self.base.camera.lookAt(*self.target)
        return Task.cont

# --- 2. GEOMETRY ---
def create_cylinder(name, radius=1.0, height=3.0, segments=64, color=(0.6, 0.7, 0.8, 1), caps=True):
    format = GeomVertexFormat.getV3n3c4()
    vdata = GeomVertexData('cylinder', format, Geom.UHStatic)
    vertex = GeomVertexWriter(vdata, 'vertex'); normal = GeomVertexWriter(vdata, 'normal'); glColor = GeomVertexWriter(vdata, 'color')
    
    for i in range(segments):
        angle = (i / segments) * 2.0 * math.pi
        next_angle = ((i + 1) / segments) * 2.0 * math.pi
        x1, y1 = radius * math.cos(angle), radius * math.sin(angle)
        x2, y2 = radius * math.cos(next_angle), radius * math.sin(next_angle)
        vertex.addData3(x1, y1, -height/2); normal.addData3(math.cos(angle), math.sin(angle), 0); glColor.addData4(*color)
        vertex.addData3(x2, y2, -height/2); normal.addData3(math.cos(next_angle), math.sin(next_angle), 0); glColor.addData4(*color)
        vertex.addData3(x2, y2, height/2);  normal.addData3(math.cos(next_angle), math.sin(next_angle), 0); glColor.addData4(*color)
        vertex.addData3(x1, y1, height/2);  normal.addData3(math.cos(angle), math.sin(angle), 0); glColor.addData4(*color)

    prim = GeomTriangles(Geom.UHStatic)
    for i in range(segments):
        base = i * 4
        prim.addVertices(base+0, base+1, base+2); prim.addVertices(base+0, base+2, base+3)

    if caps:
        top_c = vdata.getNumRows(); vertex.addData3(0, 0, height/2); normal.addData3(0, 0, 1); glColor.addData4(*color)
        bot_c = vdata.getNumRows(); vertex.addData3(0, 0, -height/2); normal.addData3(0, 0, -1); glColor.addData4(*color)
        cap_start = vdata.getNumRows()
        for i in range(segments + 1):
            a = (i / segments) * 2.0 * math.pi
            x, y = radius * math.cos(a), radius * math.sin(a)
            vertex.addData3(x, y, height/2); normal.addData3(0, 0, 1); glColor.addData4(*color)
            vertex.addData3(x, y, -height/2); normal.addData3(0, 0, -1); glColor.addData4(*color)
        for i in range(segments):
            t1 = cap_start + (i*2); t2 = cap_start + ((i+1)*2)
            b1 = cap_start + (i*2)+1; b2 = cap_start + ((i+1)*2)+1
            prim.addVertices(top_c, t1, t2); prim.addVertices(bot_c, b2, b1)

    prim.closePrimitive(); geom = Geom(vdata); geom.addPrimitive(prim)
    node = GeomNode(name); node.addGeom(geom)
    return NodePath(node)

# --- 3. UI HELPERS ---
STYLE_PANEL_BG = (0, 0, 0, 0.6); STYLE_TEXT_COLOR = (0.9, 0.9, 0.9, 1); STYLE_ACCENT = (0, 0.8, 1, 1); STYLE_DANGER = (1, 0.2, 0.2, 1)

def make_panel(parent, rect):
    return DirectFrame(parent=parent, frameColor=STYLE_PANEL_BG, frameSize=rect, relief=DGG.FLAT)
def make_slider(parent, pos, text, min_v, max_v, default_v, command):
    lbl = DirectLabel(parent=parent, text=text, scale=0.045, pos=(pos[0], pos[1], pos[2]+0.08),
                      text_fg=STYLE_TEXT_COLOR, text_align=TextNode.ALeft, frameColor=(0,0,0,0))
    return DirectSlider(parent=parent, range=(min_v, max_v), value=default_v, pageSize=(max_v-min_v)/10,
                        command=command, scale=0.35, pos=pos, thumb_frameColor=(0.8, 0.8, 0.8, 1), thumb_relief=DGG.FLAT, frameColor=(0.3, 0.3, 0.3, 1)), lbl

# --- 4. GRAPH ---
class RealTimeGraph:
    def __init__(self, parent, pos, size, max_points=200):
        self.max_points = max_points; self.data = [0.0] * max_points; self.setpoint_data = [0.0] * max_points
        self.width, self.height = size; self.x_pos, self.z_pos = pos
        self.bg = DirectFrame(parent=parent, frameColor=STYLE_PANEL_BG, frameSize=(pos[0], pos[0]+size[0], pos[1], pos[1]+size[1]))
        self.line_node = self.bg.attachNewNode("graph_lines")
        OnscreenText(parent=self.bg, text="500K", pos=(pos[0]-0.02, pos[1]+size[1]-0.05), scale=0.04, fg=STYLE_TEXT_COLOR, align=TextNode.ARight)
        OnscreenText(parent=self.bg, text="200K", pos=(pos[0]-0.02, pos[1]+0.02), scale=0.04, fg=STYLE_TEXT_COLOR, align=TextNode.ARight)

    def update(self, new_value, setpoint_val, min_val=200, max_val=500):
        self.data.pop(0); self.data.append(new_value); self.setpoint_data.pop(0); self.setpoint_data.append(setpoint_val)
        self.line_node.removeNode(); segs = LineSegs()
        segs.setThickness(2.0); segs.setColor(0, 1, 1, 1)
        for i in range(self.max_points - 1):
            y1 = max(0, min(1, (self.data[i] - min_val)/(max_val-min_val))); y2 = max(0, min(1, (self.data[i+1] - min_val)/(max_val-min_val)))
            segs.moveTo(self.x_pos + (i/self.max_points)*self.width, 0, self.z_pos + y1*self.height)
            segs.drawTo(self.x_pos + ((i+1)/self.max_points)*self.width, 0, self.z_pos + y2*self.height)
        segs.setColor(0, 1, 0, 0.4); y_set = (setpoint_val - min_val)/(max_val - min_val)
        if 0 <= y_set <= 1: sy = self.z_pos + y_set * self.height; segs.moveTo(self.x_pos, 0, sy); segs.drawTo(self.x_pos + self.width, 0, sy)
        self.line_node = self.bg.attachNewNode(segs.create())

# --- 5. PHYSICS ---
class PIDController:
    def __init__(self, Kp=0.1, Ki=0.05, Kd=0.01):
        self.Kp, self.Ki, self.Kd = Kp, Ki, Kd; self.prev_error, self.integral = 0, 0
    def update(self, setpoint, measured, dt):
        error = measured - setpoint; self.integral += error * dt; derivative = (error - self.prev_error) / dt
        out = (self.Kp * error) + (self.Ki * self.integral) + (self.Kd * derivative)
        self.prev_error = error; return max(0.0, min(1.0, out))

class ReactorPhysics:
    def __init__(self):
        self.reset(); self.pid = PIDController(Kp=0.05, Ki=0.02, Kd=0.01)
    def reset(self):
        self.Ca, self.T = 1.0, 300.0; self.tau, self.Cin_set, self.Tin_set = 10.0, 1.0, 300.0
        self.Ea_R, self.A_pre, self.DeltaH = 2500.0, 1000.0, 500.0; self.auto_mode, self.temp_setpoint = False, 300.0
        self.valve_target, self.valve_pos, self.valve_lag = 0.0, 0.0, 1.5; self.T_coolant = 280.0
        
        # --- PHYSICS FIX: BOOST COOLING EFFICIENCY ---
        # Increased from 5.0 to 25.0 so the valve acts more powerful
        self.UA_max = 25.0 
        
        self.k_val = 0.0
    def update(self, dt):
        actual_Tin = self.Tin_set + random.gauss(0, 0.5)
        if self.auto_mode: self.valve_target = self.pid.update(self.temp_setpoint, self.T, dt)
        self.valve_pos = max(0.0, min(1.0, self.valve_pos + (self.valve_target - self.valve_pos) / self.valve_lag * dt))
        
        self.k_val = self.A_pre * math.exp(-self.Ea_R / self.T)
        rate = self.k_val * self.Ca
        
        self.Ca += ((self.Cin_set - self.Ca)/self.tau - rate) * dt
        heat = self.DeltaH * rate - (self.valve_pos * self.UA_max * (self.T - self.T_coolant))
        self.T += ((actual_Tin - self.T)/self.tau + heat) * dt
        return self.T, self.Ca, rate, self.valve_pos, self.k_val

# --- 6. MAIN DASHBOARD ---
class IndustrialDashboard(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)
        self.setBackgroundColor(0.05, 0.05, 0.1)
        self.cam_controller = CameraController(self, target_pos=(0,0,1))
        
        self.setup_lighting() 
        self.build_lab_reactor() 
        
        # Grid
        segs = LineSegs(); segs.setColor(0.3, 0.3, 0.3, 0.3)
        for i in range(-15, 16):
            segs.moveTo(i*2, -20, -4.5); segs.drawTo(i*2, 20, -4.5)
            segs.moveTo(-20, i*2, -4.5); segs.drawTo(20, i*2, -4.5)
        self.render.attachNewNode(segs.create())

        self.physics = ReactorPhysics()
        self.setup_gui()
        self.graph = RealTimeGraph(self.aspect2d, pos=(0.5, 0.0), size=(0.8, 0.5))
        self.taskMgr.add(self.update_loop, "SimLoop")

    def build_lab_reactor(self):
        self.reactor_root = self.render.attachNewNode("LabReactor")
        col_steel = (0.3, 0.3, 0.35, 1) 
        col_glass = (0.8, 0.9, 1.0, 0.2) 
        col_liquid = (0.9, 0.9, 0.9, 0.9)

        # Glass & Liquid
        self.glass_shell = create_cylinder("GlassShell", radius=2.0, height=5.0, color=col_glass); self.glass_shell.reparentTo(self.reactor_root); self.glass_shell.setZ(0.5); self.glass_shell.setTransparency(TransparencyAttrib.MAlpha); self.glass_shell.setTwoSided(True)
        self.liquid = create_cylinder("Liquid", radius=1.9, height=4.5, color=col_liquid); self.liquid.reparentTo(self.reactor_root); self.liquid.setZ(0.25); self.liquid.setTransparency(TransparencyAttrib.MAlpha)
        
        # Agitator (SAFE - NO CHAINING)
        self.agitator_node = self.reactor_root.attachNewNode("Agitator")
        
        shaft = create_cylinder("Shaft", radius=0.1, height=7.0, color=col_steel)
        shaft.reparentTo(self.agitator_node)
        shaft.setZ(2.0)
        
        b1 = create_cylinder("Blade1", radius=1.6, height=0.4, color=col_steel, segments=4)
        b1.reparentTo(self.agitator_node)
        b1.setZ(-1.5)
        b1.setSx(0.1)
        
        b2 = create_cylinder("Blade2", radius=1.6, height=0.4, color=col_steel, segments=4)
        b2.reparentTo(self.agitator_node)
        b2.setZ(-1.5)
        b2.setSy(0.1)
        
        motor = create_cylinder("Motor", radius=0.8, height=1.5, color=(0.2, 0.2, 0.2, 1))
        motor.reparentTo(self.reactor_root)
        motor.setZ(4.5)
        
        lid = create_cylinder("Lid", radius=2.0, height=0.2, color=col_steel)
        lid.reparentTo(self.reactor_root)
        lid.setZ(3.1)
        
        # Piping (SAFE - NO CHAINING)
        self.in_pipe = create_cylinder("InPipe", radius=0.25, height=3.0, color=col_steel)
        self.in_pipe.reparentTo(self.reactor_root)
        self.in_pipe.setPos(-2.5, 0, 2.0) 
        self.in_pipe.setHpr(90, 90, 0) 
        
        self.out_pipe = create_cylinder("OutPipe", radius=0.25, height=3.0, color=col_steel)
        self.out_pipe.reparentTo(self.reactor_root)
        self.out_pipe.setPos(0, 0, -3.2) 

        mat = Material()
        mat.setSpecular(Vec4(1,1,1,1))
        mat.setShininess(128.0)
        self.reactor_root.setMaterial(mat)

    # --- FIXED LIGHTING SETUP ---
    def setup_lighting(self):
        # 1. Ambient (Fill Light)
        alight = AmbientLight('alight')
        alight.setColor(Vec4(0.5, 0.5, 0.5, 1)) 
        self.render.setLight(self.render.attachNewNode(alight))
        
        # 2. Key Light (Front-Right)
        dlight = DirectionalLight('key_light')
        dlight.setColor(Vec4(0.9, 0.9, 0.9, 1)) 
        dlnp = self.render.attachNewNode(dlight)
        dlnp.setHpr(-45, -30, 0)
        self.render.setLight(dlnp)

        # 3. Rim Light (Back-Left)
        rlight = DirectionalLight('rim_light')
        rlight.setColor(Vec4(0.7, 0.7, 0.8, 1)) 
        rlnp = self.render.attachNewNode(rlight)
        rlnp.setHpr(120, -45, 0) 
        self.render.setLight(rlnp)
        
        # 4. Highlight Point Light
        plight = PointLight('plight')
        plight.setColor(Vec4(1.0, 0.9, 0.8, 1)) 
        plight.setAttenuation(Vec3(1, 0.02, 0.005)) 
        plnp = self.render.attachNewNode(plight)
        plnp.setPos(3, -8, 8) 
        self.render.setLight(plnp)

    def setup_gui(self):
        # LEFT PANEL
        self.pnl_controls = make_panel(self.aspect2d, (-1.3, -0.4, -0.9, 0.9))
        OnscreenText(parent=self.pnl_controls, text="CSTR CONTROLS", pos=(-0.85, 0.8), scale=0.07, fg=STYLE_ACCENT, align=TextNode.ACenter, font=self.loader.loadFont('cmtt12'))
        self.sl_tin, self.lbl_tin = make_slider(self.pnl_controls, (-0.85, 0, 0.6), "Feed Temp (Tin): 300K", 280, 350, 300, self.update_inputs)
        self.sl_cin, self.lbl_cin = make_slider(self.pnl_controls, (-0.85, 0, 0.4), "Feed Conc (Cin): 1.0M", 0.5, 2.5, 1.0, self.update_inputs)
        line = LineSegs(); line.setColor(0.5, 0.5, 0.5, 0.5); line.moveTo(-1.2, 0, 0.25); line.drawTo(-0.5, 0, 0.25); self.pnl_controls.attachNewNode(line.create())
        OnscreenText(parent=self.pnl_controls, text="COOLING SYSTEM", pos=(-0.85, 0.15), scale=0.06, fg=STYLE_TEXT_COLOR, align=TextNode.ACenter)
        
        # --- GUI FIX: ADD PADDING TO BUTTON ---
        # pad=(x, y) adds space around the text so the green box expands
        self.btn_mode = DirectButton(parent=self.pnl_controls, text="MODE: MANUAL", scale=0.06, pos=(-0.85, 0, 0.0), 
                                     command=self.toggle_mode, frameColor=(0.2, 0.2, 0.2, 1), 
                                     text_fg=STYLE_TEXT_COLOR, relief=DGG.RAISED,
                                     pad=(0.3, 0.1)) # <--- ADDED PADDING HERE

        self.sl_valve, self.lbl_valve = make_slider(self.pnl_controls, (-0.85, 0, -0.2), "Valve Open: 0%", 0, 1, 0, self.update_manual_valve)
        self.sl_tcool, self.lbl_tcool = make_slider(self.pnl_controls, (-0.85, 0, -0.4), "Coolant Temp: 280K", 270, 310, 280, self.update_tcool)
        self.btn_reset = DirectButton(parent=self.pnl_controls, text="EMERGENCY RESET", scale=0.06, pos=(-0.85, 0, -0.8), command=self.reset_sim, frameColor=STYLE_DANGER, text_fg=(1,1,1,1), relief=DGG.RAISED)
        self.lbl_main_temp = OnscreenText(parent=self.aspect2d, text="300.0 K", pos=(0, 0.85), scale=0.12, fg=(1, 1, 1, 1), align=TextNode.ACenter, font=self.loader.loadFont('cmtt12'))
        OnscreenText(parent=self.aspect2d, text="CURRENT TEMPERATURE", pos=(0, 0.95), scale=0.04, fg=(0.7, 0.7, 0.7, 1))

        # RIGHT INFO PANEL
        self.pnl_info = make_panel(self.aspect2d, (0.4, 1.3, 0.55, 0.9)) # Top Right
        OnscreenText(parent=self.pnl_info, text="REACTION DATA", pos=(0.85, 0.8), scale=0.06, fg=STYLE_ACCENT, align=TextNode.ACenter, font=self.loader.loadFont('cmtt12'))
        
        self.txt_eq1 = OnscreenText(parent=self.pnl_info, text="Rxn: A -> B + Heat", pos=(0.45, 0.72), scale=0.045, fg=STYLE_TEXT_COLOR, align=TextNode.ALeft)
        self.txt_eq2 = OnscreenText(parent=self.pnl_info, text="Rate = k * [A]", pos=(0.45, 0.67), scale=0.045, fg=STYLE_TEXT_COLOR, align=TextNode.ALeft)
        self.txt_eq3 = OnscreenText(parent=self.pnl_info, text="k = A * exp(-Ea/RT)", pos=(0.45, 0.62), scale=0.045, fg=STYLE_TEXT_COLOR, align=TextNode.ALeft)
        
        self.lbl_kval = OnscreenText(parent=self.pnl_info, text="k (Rate Const): 0.00", pos=(0.45, 0.55), scale=0.045, fg=(1, 1, 0, 1), align=TextNode.ALeft)
        self.lbl_conc = OnscreenText(parent=self.pnl_info, text="Conc [A]: 1.00 M", pos=(0.85, 0.55), scale=0.045, fg=(0, 1, 1, 1), align=TextNode.ALeft)

    def update_inputs(self): self.physics.Tin_set = self.sl_tin['value']; self.physics.Cin_set = self.sl_cin['value']; self.lbl_tin['text'] = f"Feed Temp: {self.sl_tin['value']:.1f}K"; self.lbl_cin['text'] = f"Feed Conc: {self.sl_cin['value']:.1f}M"
    def update_manual_valve(self):
        if not self.physics.auto_mode: val = self.sl_valve['value']; self.physics.valve_target = val; self.lbl_valve['text'] = f"Valve Open: {int(val*100)}%"
    def update_tcool(self): val = self.sl_tcool['value']; self.physics.T_coolant = val; self.lbl_tcool['text'] = f"Coolant Temp: {int(val)}K"
    def toggle_mode(self):
        self.physics.auto_mode = not self.physics.auto_mode
        if self.physics.auto_mode: self.btn_mode['text'] = "MODE: AUTO (PID)"; self.btn_mode['frameColor'] = (0, 0.8, 0, 1); self.lbl_valve['text'] = "PID Active"
        else: self.btn_mode['text'] = "MODE: MANUAL"; self.btn_mode['frameColor'] = (0.2, 0.2, 0.2, 1); self.update_manual_valve()
    def reset_sim(self): 
        self.physics.reset(); self.sl_valve['value'] = 0; self.sl_tcool['value'] = 280; self.update_inputs(); 
        if self.physics.auto_mode: self.toggle_mode()

    def update_loop(self, task):
        dt = globalClock.getDt()
        T, C, rate, v_pos, k_val = self.physics.update(dt) 
        
        self.graph.update(T, self.physics.temp_setpoint)
        self.lbl_main_temp.setText(f"{T:.1f} K")
        
        # Info Panel
        self.lbl_kval.setText(f"k (Rate): {k_val:.4f}")
        self.lbl_conc.setText(f"Conc [A]: {C:.2f} M")

        danger = max(0.0, min(1.0, (T - 300) / 150.0))
        self.lbl_main_temp.setFg((1, 1 - danger, 1 - danger, 1))
        self.liquid.setColorScale(1.0, 1.0 - danger, 1.0 - danger, 0.9)
        self.in_pipe.setColorScale(*interpolate_pipe_color(self.physics.Tin_set, 280, 350))
        self.out_pipe.setColorScale(*interpolate_pipe_color(T, 300, 450))
        
        self.agitator_node.setH(task.time * 200)
        if self.physics.auto_mode: self.sl_valve['value'] = v_pos; self.lbl_valve['text'] = f"PID Valve: {int(v_pos*100)}%"
        return Task.cont

if __name__ == "__main__":
    app = IndustrialDashboard()
    app.run()