# scenes/scene_06.py
import bpy
import math
import os
import sys

SCENE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCENE_DIR)
sys.path.insert(0, os.path.join(PROJECT_DIR, "core"))
import base_setup as bs

SCENE_DURATION = 8
FPS = 30
OUT_MP4 = os.path.join(PROJECT_DIR, "renders", "scene_06.mp4")
os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)

scene = bs.init_scene(duration_sec=SCENE_DURATION, fps=FPS, output_mp4=OUT_MP4,
                      mood="abyssal_void", fog_density=0.030)
end_f = scene.frame_end


def F(sec):
    return int(round(sec * FPS))


bs.spawn_acheron_interior(width=4.6, height=3.2, window_y=3.4, depth_start=-3.0,
                          trim_color=(0.10, 0.80, 1.0, 1.0), rib_count=5, rib_spacing=1.0)

# Konsol + proyektor kiblat (jarum emas terkunci, sebagai latar kiri)
bs.spawn_console_desk(location=(0, 1.0, 0), width=1.5, depth=0.7, height=0.95,
                      screen_color=(0.05, 0.80, 1.0, 1.0))
ped_mat = bs.make_weathered_metal("ProjectorPedestal", (0.045, 0.055, 0.075, 1.0), metallic=0.7)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.42, depth=0.82, location=(0, 1.8, 0.41))
pedestal = bpy.context.active_object
pedestal.data.materials.append(ped_mat)
bs.apply_detail_stack(pedestal, 0.02)
proj = bs.spawn_qibla_projector(location=(0, 1.8, 0.82), radius=0.42, needle_length=0.95)
proj["needle_pivot"].rotation_euler[2] = 0.0

# Sajadah + Ahmad berlutut menghadap jendela (membelakangi kamera)
bs.spawn_prayer_mat(location=(1.2, 1.5, 0), rot_z_deg=0)
ahmad = bs.spawn_stylized_crew(
    "Ahmad", location=(1.2, 1.7, 0),
    suit_color=(0.05, 0.22, 0.30, 1.0), skin_color=(0.55, 0.38, 0.27, 1.0),
    accent_color=(1.0, 0.72, 0.25, 1.0), pose="kneeling", headwear="cap", prop="none")

# Kepala menunduk pelan (3.0 - 7.0 dtk)
head = ahmad["head"]
for f, pitch in ((1, 0.0), (F(3.0), 0.0), (F(7.0), -22.0), (end_f, -22.0)):
    head.rotation_euler = (math.radians(pitch), 0, 0)
    head.keyframe_insert(data_path="rotation_euler", frame=f)

# Entitas tersembunyi di balik gelap: kelopak tertutup, mata tidak menyala
eye = bs.spawn_void_colossus_eye(location=(0, 6.2, 1.5))

# Pencahayaan minim: spotlight emas di sajadah, rim dari jendela untuk siluet
bs.add_dramatic_spotlight(location=(1.2, 0.8, 3.4), target_loc=(1.2, 1.7, 0.5), color=(1.0, 0.75, 0.40),
                          energy=2400, spot_deg=24, fade_in_frames=(1, 10))
bs.setup_mood_lighting("abyssal_void", key_energy=250, rim_energy=1100, fill_energy=90)

bs.spawn_atmospheric_particles(count=40, bounds=((-2.0, 2.0), (-1.0, 3.2), (0.3, 3.0)),
                               color=(1.0, 0.75, 0.30, 1.0), size=0.012,
                               drift=(0.03, 0.06, 0.20), seed=606)

# Kamera low-angle push-in menuju jendela
cam, target = bs.setup_camera(cam_loc=(1.2, -0.7, 0.35), target_loc=(1.2, 3.4, 1.1), lens=28)
bs.animate_camera_move(cam, target,
                       cam_start=(1.2, -0.7, 0.35), cam_end=(1.2, 0.5, 0.45),
                       target_start=(1.2, 3.4, 1.1), target_end=(1.2, 3.4, 1.35),
                       frame_start=1, frame_end=end_f)

PREVIEW_SEC = os.environ.get("PREVIEW_SEC")
PREVIEW_FRAME = os.environ.get("PREVIEW_FRAME")
if PREVIEW_SEC or PREVIEW_FRAME:
    scene.render.resolution_percentage = 50
    scene.eevee.taa_render_samples = 8
if PREVIEW_FRAME:
    scene.frame_set(int(PREVIEW_FRAME))
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = os.path.join(PROJECT_DIR, "renders", "preview_06_f" + PREVIEW_FRAME + ".png")
    bpy.ops.render.render(write_still=True)
elif PREVIEW_SEC:
    scene.frame_end = min(end_f, max(1, int(round(float(PREVIEW_SEC) * FPS))))
    scene.render.filepath = os.path.join(PROJECT_DIR, "renders", "preview_06.mp4")
    bpy.ops.render.render(animation=True)
else:
    bpy.ops.render.render(animation=True)
