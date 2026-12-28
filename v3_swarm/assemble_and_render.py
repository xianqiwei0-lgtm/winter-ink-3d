"""
Blender 5.2.2 LTS — V4 Swarm Master Integrator, Single-Process GPU Renderer & VSE Muxer
Owns:
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\assemble_and_render.py
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\winter_swarm_v4.blend
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\previews_v4\\*
  - D:\\WXQ77\\Blender_Winter_Ink\\v3_swarm\\frames_v4\\*
  - D:\\WXQ77\\Blender_Winter_Ink\\output\\winter_v4_inkwash_1080p.mp4

CLI Modes (after `--`):
  --build              Build scene from modules, configure EEVEE + VSE audio, save winter_swarm_v4.blend
  --previews           Also render 6 Full-HD (1920x1080) keyframe stills into previews_v4/ with timing report
  --frames 15,70,...   Optional explicit frame list override for --previews
  --render-frames      Single-process full animation render (1..450) to frames_v4/frame_####.png (use with opened .blend)
  --mux-mp4            Combine frames_v4/frame_0001..0450.png + high_impact_142bpm.wav -> winter_v4_inkwash_1080p.mp4
"""
import json
import os
import sys
import time
import bpy

SWARM_DIR = r"D:\WXQ77\Blender_Winter_Ink\v3_swarm"
PROJECT_DIR = r"D:\WXQ77\Blender_Winter_Ink"

if SWARM_DIR not in sys.path:
    sys.path.insert(0, SWARM_DIR)

BEATS_PATH = os.path.join(SWARM_DIR, "audio", "beats_v3.json")
DEFAULT_AUDIO_PATH = os.path.join(SWARM_DIR, "audio", "high_impact_142bpm.wav")
BLEND_OUT = os.path.join(SWARM_DIR, "winter_swarm_v4.blend")
PREVIEW_DIR = os.path.join(SWARM_DIR, "previews_v4")
FRAMES_DIR = os.path.join(SWARM_DIR, "frames_v4")
VIDEO_OUT = os.path.join(PROJECT_DIR, "output", "winter_v4_inkwash_1080p.mp4")


def load_beats():
    if not os.path.exists(BEATS_PATH):
        raise FileNotFoundError(f"Missing beats JSON: {BEATS_PATH}")
    with open(BEATS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_audio_path(beats_data):
    candidate = beats_data.get("audio_path", DEFAULT_AUDIO_PATH)
    if candidate and os.path.exists(candidate):
        return os.path.abspath(candidate)
    return os.path.abspath(DEFAULT_AUDIO_PATH)


def ev_frame(beats_data, label, fallback):
    for ev in beats_data.get("events", []):
        if ev.get("label") == label:
            return int(ev["frame"])
    return int(fallback)


def configure_high_speed_render_and_audio(scene, beats_data, audio_path):
    fps = int(beats_data.get("fps", 30))
    total_frames = int(beats_data.get("total_frames", 450))

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = total_frames

    # EXPRESS High-Speed + Crisp-Grain Render Tuning (coordinator #13: 10 TAA samples, 6 MB steps, half-res raytrace)
    scene.eevee.taa_render_samples = 10
    scene.eevee.use_raytracing = True
    rto = getattr(scene.eevee, "ray_tracing_options", None)
    if rto is not None and hasattr(rto, "resolution_scale"):
        enum_ids = [it.identifier for it in rto.bl_rna.properties["resolution_scale"].enum_items]
        if "2" in enum_ids:
            rto.resolution_scale = "2"
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.eevee.motion_blur_steps = 6

    # Attach 142 BPM audio in VSE
    scene.sequence_editor_create()
    se = scene.sequence_editor
    strips = se.strips if hasattr(se, "strips") else se.sequences
    for s in list(strips):
        strips.remove(s)
    if os.path.exists(audio_path):
        snd = strips.new_sound(
            name="HighImpact142BPM",
            filepath=audio_path,
            channel=1,
            frame_start=1,
        )
        print(f"[Integrator] Attached VSE sound strip: {audio_path} (strip={snd.name})")
    else:
        raise FileNotFoundError(f"Missing soundtrack WAV: {audio_path}")

    # Default blend output configuration: 1080p H.264 MP4 + AAC 192kbps
    os.makedirs(os.path.dirname(VIDEO_OUT), exist_ok=True)
    scene.render.filepath = VIDEO_OUT
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.audio_codec = "AAC"
    scene.render.ffmpeg.audio_bitrate = 192


def build_and_save_scene(beats_data):
    from shader_grain_module import (
        create_burst_grain_controller,
        build_all_materials,
        setup_gritty_compositor,
    )
    from world_fpv_module import (
        get_bursts_list,
        build_entire_world_and_camera,
    )

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    total_frames = int(beats_data.get("total_frames", 450))
    audio_path = resolve_audio_path(beats_data)

    # 1. Burst list from world_fpv_module
    bursts = get_bursts_list(beats_data)
    print(f"[Integrator] Loaded {len(bursts)} canyon bursts from world_fpv_module.")

    # 2. Shader controller & tactile grain/pigment materials
    ctrl_group = create_burst_grain_controller(bursts, total_frames=total_frames)
    mats_dict = build_all_materials(ctrl_group)
    print(f"[Integrator] Built shader controller & {len(mats_dict)} materials.")

    # 3. 3D world, explosive particles, snow, desk scroll finale & FPV camera
    cam_obj = build_entire_world_and_camera(scene, mats_dict, ctrl_group, beats_data)
    if cam_obj is not None:
        scene.camera = cam_obj
    if scene.camera is None:
        for obj in scene.objects:
            if obj.type == "CAMERA":
                scene.camera = obj
                break
    print(f"[Integrator] Active camera: {scene.camera.name if scene.camera else 'NONE'}")

    # 4. Gritty screen-space film/paper grain & controlled bloom compositor
    setup_gritty_compositor(scene)

    # 5. High-speed EEVEE + motion blur + VSE audio + MP4 settings
    configure_high_speed_render_and_audio(scene, beats_data, audio_path)

    # Ensure sensible AgX color management if neither module explicitly changed view_transform/look
    try:
        if scene.view_settings.view_transform in ("", "Filmic"):
            scene.view_settings.view_transform = "AgX"
    except Exception:
        pass

    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"[Integrator] Saved {BLEND_OUT} in {time.time() - t0:.2f}s")
    return scene


def get_default_preview_frames(beats_data):
    return [
        ("01_high_panorama", 15),
        ("02_pagoda_orbit", 70),
        ("03_cranes_waterfall", 110),
        ("04_grand_valley_panorama", 200),
        ("05_climax_explosion", 255),
        ("06_desk_scroll_finale", 436),
    ]


def render_keyframe_previews(scene, beats_data, explicit_frames=None):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    default_tags = {f: tag for tag, f in get_default_preview_frames(beats_data)}
    if explicit_frames:
        items = [
            (default_tags.get(f, f"preview_{idx + 1:02d}"), f)
            for idx, f in enumerate(explicit_frames)
        ]
    else:
        items = get_default_preview_frames(beats_data)

    scene.render.use_sequencer = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 0

    t0 = time.time()
    rendered = []
    timings = []
    for tag, frame_num in items:
        tf = time.time()
        scene.frame_set(frame_num)
        out_png = os.path.join(PREVIEW_DIR, f"{tag}_f{frame_num:03d}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        dt = time.time() - tf
        timings.append((frame_num, dt))
        print(f"[Integrator] Rendered 1080p keyframe still F{frame_num:03d} -> {out_png} ({dt:.2f}s)")
        rendered.append((tag, frame_num, out_png, dt))
    total_dt = time.time() - t0
    avg_dt = sum(dt for _, dt in timings) / max(len(timings), 1)
    print(
        f"[Integrator] TIMING SUMMARY: {len(rendered)} stills in {total_dt:.2f}s "
        f"(avg {avg_dt:.2f}s/frame | per-frame: "
        + ", ".join(f"F{fn}={dt:.2f}s" for fn, dt in timings)
        + ")"
    )
    return rendered


def mux_frames_and_audio_to_mp4(beats_data):
    t0 = time.time()
    fps = int(beats_data.get("fps", 30))
    total_frames = int(beats_data.get("total_frames", 450))
    audio_path = resolve_audio_path(beats_data)

    missing = []
    frame_files = []
    for f in range(1, total_frames + 1):
        fname = f"frame_{f:04d}.png"
        fpath = os.path.join(FRAMES_DIR, fname)
        if not os.path.exists(fpath):
            missing.append(fname)
        frame_files.append(fname)
    if missing:
        raise FileNotFoundError(
            f"Cannot mux MP4: missing {len(missing)} PNG frames (first missing: {missing[0]})"
        )

    def _run_vse_encode(crf_mode):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.resolution_x = 1920
        scene.render.resolution_y = 1080
        scene.render.resolution_percentage = 100
        scene.render.fps = fps
        scene.frame_start = 1
        scene.frame_end = total_frames

        # PNGs already have AgX / compositor tonemapping baked in -> Standard 1:1 output
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
        scene.view_settings.gamma = 1.0

        scene.sequence_editor_create()
        se = scene.sequence_editor
        strips = se.strips if hasattr(se, "strips") else se.sequences

        first_png_path = os.path.join(FRAMES_DIR, frame_files[0])
        img_strip = strips.new_image(
            name="Master1080pFrames",
            filepath=first_png_path,
            channel=2,
            frame_start=1,
        )
        for fname in frame_files[1:]:
            img_strip.elements.append(fname)

        snd_strip = strips.new_sound(
            name="HighImpact142BPM",
            filepath=audio_path,
            channel=1,
            frame_start=1,
        )
        print(f"[Integrator] VSE mux strips ready ({crf_mode}): {len(frame_files)} PNG frames + {snd_strip.name}")

        os.makedirs(os.path.dirname(VIDEO_OUT), exist_ok=True)
        scene.render.use_sequencer = True
        scene.render.filepath = VIDEO_OUT
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = crf_mode
        scene.render.ffmpeg.ffmpeg_preset = "GOOD"
        scene.render.ffmpeg.audio_codec = "AAC"
        scene.render.ffmpeg.audio_bitrate = 192

        bpy.ops.render.render(animation=True)
        return os.path.getsize(VIDEO_OUT) / (1024.0 * 1024.0)

    size_mb = _run_vse_encode("HIGH")
    if size_mb < 9.0:
        print(f"[Integrator] HIGH CRF yielded {size_mb:.2f} MB; upgrading to PERC_LOSSLESS to preserve full tactile grain!")
        size_mb = _run_vse_encode("PERC_LOSSLESS")
    print(f"[Integrator] Muxed {VIDEO_OUT} ({size_mb:.2f} MB) in {time.time() - t0:.2f}s")


def configure_and_render_png_sequence(scene, start_f=None, end_f=None):
    """Single-process headless render of 1080p PNG frames into frames_v4/frame_####.png."""
    os.makedirs(FRAMES_DIR, exist_ok=True)
    scene.render.use_sequencer = False
    scene.eevee.taa_render_samples = 10
    scene.eevee.motion_blur_steps = 6
    scene.render.motion_blur_shutter = 0.45
    rto = getattr(scene.eevee, "ray_tracing_options", None)
    if rto is not None and hasattr(rto, "resolution_scale"):
        enum_ids = [it.identifier for it in rto.bl_rna.properties["resolution_scale"].enum_items]
        if "2" in enum_ids:
            rto.resolution_scale = "2"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 0
    scene.render.use_file_extension = True
    scene.render.use_overwrite = True
    scene.render.use_placeholder = False
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_####")

    sf = int(start_f) if start_f is not None else 1
    ef = int(end_f) if end_f is not None else int(scene.frame_end)
    scene.frame_start = sf
    scene.frame_end = ef
    n_frames = max(ef - sf + 1, 1)
    print(
        f"[Integrator] Single-process PNG render F{sf:04d}..F{ef:04d} ({n_frames} frames, "
        f"taa=10, mb=6, half-res RT, png comp=0) -> {scene.render.filepath}"
    )
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    elapsed = time.time() - t0
    print(
        f"[Integrator] Completed F{sf:04d}..F{ef:04d} ({n_frames} frames) in "
        f"{elapsed:.2f}s ({elapsed / n_frames:.2f}s/frame)"
    )


def parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if "--render-frames" in argv or "--chunk-setup" in argv:
        sf = int(argv[argv.index("--start") + 1]) if "--start" in argv else None
        ef = int(argv[argv.index("--end") + 1]) if "--end" in argv else None
        return ("render_frames", sf, ef), False, False, None
    do_mux = "--mux-mp4" in argv
    do_previews = "--previews" in argv
    do_build = ("--build" in argv) or do_previews or (not do_mux)
    explicit_frames = None
    if "--frames" in argv:
        idx = argv.index("--frames")
        if idx + 1 < len(argv):
            explicit_frames = [int(x.strip()) for x in argv[idx + 1].split(",") if x.strip()]
    return do_build, do_previews, do_mux, explicit_frames


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(FRAMES_DIR, exist_ok=True)

    do_build, do_previews, do_mux, explicit_frames = parse_cli_args()
    if isinstance(do_build, tuple) and do_build[0] == "render_frames":
        configure_and_render_png_sequence(bpy.context.scene, start_f=do_build[1], end_f=do_build[2])
        return

    beats_data = load_beats()

    if do_mux:
        mux_frames_and_audio_to_mp4(beats_data)
        return

    if do_build:
        scene = build_and_save_scene(beats_data)
        if do_previews:
            render_keyframe_previews(scene, beats_data, explicit_frames=explicit_frames)


if __name__ == "__main__":
    main()
