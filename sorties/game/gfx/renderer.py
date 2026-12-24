"""Renderer OpenGL : passe 3D dans un FBO, post-processing, HUD.

Pipeline par image :
1. Rendu 3D (sol, murs, entités) dans une texture offscreen (FBO).
2. Post-processing vers l'écran : vignette, grain, aberration chromatique,
   teinte de phase, flash de dégâts, flash blanc, fondu.
3. HUD 2D (pygame) uploadé en texture et dessiné par-dessus.
"""

import numpy as np
import pygame
import OpenGL.GL as gl

from .. import config
from ..math_utils import normal_matrix, rotation_x, scaling, translation
from .mesh import Mesh
from .shader import ShaderProgram

SCENE_VERT = """#version 330 core
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;

uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProj;
uniform mat3 uNormalMat;

out vec3 vWorldPos;
out vec3 vNormal;

void main()
{
    vec4 world = uModel * vec4(aPos, 1.0);
    vWorldPos = world.xyz;
    vNormal = normalize(uNormalMat * aNormal);
    gl_Position = uProj * uView * world;
}
"""

SCENE_FRAG = """#version 330 core
in vec3 vWorldPos;
in vec3 vNormal;
out vec4 fragColor;

uniform vec3 uColor;
uniform vec3 uTileColor;
uniform vec3 uEmissive;
uniform float uShininess;
uniform float uAlpha;
uniform int uChecker;
uniform vec3 uLightDir;
uniform vec3 uLightColor;
uniform vec3 uAmbient;
uniform vec3 uFogColor;
uniform float uFogNear;
uniform float uFogFar;
uniform vec3 uCameraPos;

void main()
{
    vec3 base = uColor;
    if (uChecker == 1) {
        vec2 cell = floor(vWorldPos.xz);
        float c = mod(cell.x + cell.y, 2.0);
        base = mix(uColor, uTileColor, c);
    }
    vec3 N = normalize(vNormal);
    vec3 L = normalize(-uLightDir);
    vec3 V = normalize(uCameraPos - vWorldPos);
    vec3 H = normalize(L + V);
    float diff = max(dot(N, L), 0.0);
    float spec = pow(max(dot(N, H), 0.0), uShininess);
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0);
    vec3 color = base * (uAmbient + uLightColor * diff);
    color += uLightColor * spec * 0.30;
    color += uEmissive + rim * uEmissive * 0.5;
    float dist = length(uCameraPos - vWorldPos);
    float fog = clamp((dist - uFogNear) / (uFogFar - uFogNear), 0.0, 1.0);
    color = mix(color, uFogColor, fog);
    fragColor = vec4(color, uAlpha);
}
"""

GLOW_VERT = """#version 330 core
layout(location = 0) in vec3 aPos;

uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProj;

out vec2 vUv;

void main()
{
    vUv = aPos.xy + 0.5;
    gl_Position = uProj * uView * uModel * vec4(aPos, 1.0);
}
"""

GLOW_FRAG = """#version 330 core
in vec2 vUv;
out vec4 fragColor;

uniform sampler2D uTex;
uniform vec3 uColor;
uniform float uIntensity;
uniform float uAlpha;

void main()
{
    vec4 t = texture(uTex, vUv);
    fragColor = vec4(uColor * t.rgb * uIntensity, t.a * uAlpha);
}
"""

POST_VERT = """#version 330 core
layout(location = 0) in vec3 aPos;
out vec2 vUv;

void main()
{
    vUv = aPos.xy + 0.5;
    gl_Position = vec4(aPos.xy * 2.0, 0.0, 1.0);
}
"""

POST_FRAG = """#version 330 core
in vec2 vUv;
out vec4 fragColor;

uniform sampler2D uScene;
uniform float uTime;
uniform float uDamage;
uniform float uFlash;
uniform float uFade;
uniform vec3 uTint;

float hash(vec2 p)
{
    return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void main()
{
    vec2 dir = vUv - 0.5;
    float ca = 0.0012 + uDamage * 0.005;
    vec3 color;
    color.r = texture(uScene, vUv + dir * ca).r;
    color.g = texture(uScene, vUv).g;
    color.b = texture(uScene, vUv - dir * ca).b;

    float vig = 1.0 - smoothstep(0.35, 0.85, length(dir) * 1.35);
    color *= mix(1.0, vig, 0.75);

    float grain = hash(vUv * vec2(1920.0, 1080.0) + fract(uTime) * 91.7) - 0.5;
    color += grain * 0.035;

    color = mix(color, color * uTint, 0.4);
    color = mix(color, vec3(0.85, 0.05, 0.12), uDamage * 0.32);
    color = mix(color, vec3(1.0), uFlash * 0.5);
    color *= (1.0 - uFade);
    color = pow(max(color, vec3(0.0)), vec3(0.96));
    fragColor = vec4(color, 1.0);
}
"""

HUD_FRAG = """#version 330 core
in vec2 vUv;
out vec4 fragColor;

uniform sampler2D uTex;

void main()
{
    fragColor = texture(uTex, vUv);
}
"""


def _glow_texture_rgba(size=128):
    """Texture radiale douce utilisée pour les halos, particules et ombres."""
    coords = (np.arange(size, dtype=np.float32) - (size - 1) / 2.0) / ((size - 1) / 2.0)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    radius = np.sqrt(xx * xx + yy * yy)
    falloff = np.clip(1.0 - radius, 0.0, 1.0) ** 2.2
    core = np.exp(-radius * radius * 12.0) * 0.6
    intensity = np.clip(falloff + core, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = (intensity * 255.0).astype(np.uint8)
    return rgba


class Renderer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.scene_program = ShaderProgram(SCENE_VERT, SCENE_FRAG)
        self.glow_program = ShaderProgram(GLOW_VERT, GLOW_FRAG)
        self.post_program = ShaderProgram(POST_VERT, POST_FRAG)
        self.hud_program = ShaderProgram(POST_VERT, HUD_FRAG)

        quad_verts = np.array(
            [(-0.5, -0.5, 0.0), (0.5, -0.5, 0.0), (0.5, 0.5, 0.0), (-0.5, 0.5, 0.0)],
            dtype=np.float32)
        self.quad = Mesh(quad_verts, [(0, 1, 2), (0, 2, 3)], floats_per_vertex=3)

        self.glow_texture = self._create_glow_texture()
        self._create_fbo()
        self.hud_texture = gl.glGenTextures(1)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.hud_texture)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
        gl.glTexImage2D(gl.GL_TEXTURE_2D, 0, gl.GL_RGBA, width, height, 0,
                        gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, None)

        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glDisable(gl.GL_CULL_FACE)

        self._view = None
        self._proj = None
        self._camera_pos = np.zeros(3, dtype=np.float32)

    # --- Ressources ---------------------------------------------------------

    def _create_glow_texture(self):
        rgba = _glow_texture_rgba()
        size = rgba.shape[0]
        texture = gl.glGenTextures(1)
        gl.glBindTexture(gl.GL_TEXTURE_2D, texture)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
        gl.glTexImage2D(gl.GL_TEXTURE_2D, 0, gl.GL_RGBA, size, size, 0,
                        gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, rgba.tobytes())
        return texture

    def _create_fbo(self):
        self.fbo = gl.glGenFramebuffers(1)
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbo)

        self.scene_texture = gl.glGenTextures(1)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.scene_texture)
        gl.glTexImage2D(gl.GL_TEXTURE_2D, 0, gl.GL_RGBA, self.width, self.height, 0,
                        gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, None)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
        gl.glFramebufferTexture2D(gl.GL_FRAMEBUFFER, gl.GL_COLOR_ATTACHMENT0,
                                  gl.GL_TEXTURE_2D, self.scene_texture, 0)

        self.depth_buffer = gl.glGenRenderbuffers(1)
        gl.glBindRenderbuffer(gl.GL_RENDERBUFFER, self.depth_buffer)
        gl.glRenderbufferStorage(gl.GL_RENDERBUFFER, gl.GL_DEPTH_COMPONENT24,
                                 self.width, self.height)
        gl.glFramebufferRenderbuffer(gl.GL_FRAMEBUFFER, gl.GL_DEPTH_ATTACHMENT,
                                     gl.GL_RENDERBUFFER, self.depth_buffer)

        if gl.glCheckFramebufferStatus(gl.GL_FRAMEBUFFER) != gl.GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError("Framebuffer incomplet : impossible d'initialiser le renderer.")
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)

    # --- État de caméra ------------------------------------------------------

    def set_camera(self, view, proj, camera_pos):
        self._view = view
        self._proj = proj
        self._camera_pos = np.asarray(camera_pos, dtype=np.float32)

    # --- Passe 3D ------------------------------------------------------------

    def begin_scene(self, clear_color=None):
        color = clear_color or config.COLOR_BG
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbo)
        gl.glViewport(0, 0, self.width, self.height)
        gl.glClearColor(color[0], color[1], color[2], 1.0)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glDepthMask(gl.GL_TRUE)
        gl.glDisable(gl.GL_BLEND)

    def draw_mesh(self, mesh, model, color, emissive=(0.0, 0.0, 0.0),
                  tile_color=(0.0, 0.0, 0.0), checker=0, shininess=32.0, alpha=1.0):
        program = self.scene_program
        program.use()
        program.set_matrix4("uModel", model)
        program.set_matrix4("uView", self._view)
        program.set_matrix4("uProj", self._proj)
        program.set_matrix3("uNormalMat", normal_matrix(model))
        program.set3f("uColor", color)
        program.set3f("uTileColor", tile_color)
        program.set3f("uEmissive", emissive)
        program.set1f("uShininess", shininess)
        program.set1f("uAlpha", alpha)
        program.set1i("uChecker", checker)
        program.set3f("uLightDir", (0.35, -0.85, 0.40))
        program.set3f("uLightColor", (0.95, 0.93, 0.88))
        program.set3f("uAmbient", (0.24, 0.24, 0.32))
        program.set3f("uFogColor", config.COLOR_BG)
        program.set1f("uFogNear", 20.0)
        program.set1f("uFogFar", 60.0)
        program.set3f("uCameraPos", self._camera_pos)
        mesh.draw()

    # --- Halos, particules, ombres -------------------------------------------

    def draw_glow_model(self, model, color, intensity=1.0, alpha=1.0, blend="add"):
        program = self.glow_program
        program.use()
        program.set_matrix4("uModel", model)
        program.set_matrix4("uView", self._view)
        program.set_matrix4("uProj", self._proj)
        program.set3f("uColor", color)
        program.set1f("uIntensity", intensity)
        program.set1f("uAlpha", alpha)
        program.set1i("uTex", 0)
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.glow_texture)
        gl.glEnable(gl.GL_BLEND)
        gl.glDepthMask(gl.GL_FALSE)
        if blend == "add":
            gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE)
        else:
            gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        self.quad.draw()
        gl.glDepthMask(gl.GL_TRUE)
        gl.glDisable(gl.GL_BLEND)

    def draw_glow(self, camera, center, size, color, intensity=1.0, alpha=1.0):
        self.draw_glow_model(camera.billboard(center, size), color, intensity, alpha)

    def draw_floor_glow(self, center, size, color, intensity=1.0, alpha=1.0, blend="add"):
        model = (translation(center[0], center[1], center[2])
                 @ rotation_x(-np.pi / 2.0) @ scaling(size))
        self.draw_glow_model(model, color, intensity, alpha, blend=blend)

    def draw_shadow(self, x, z, size, alpha=0.45):
        self.draw_floor_glow((x, 0.02, z), size, (0.0, 0.0, 0.0),
                             intensity=1.0, alpha=alpha, blend="alpha")

    # --- Post-processing ------------------------------------------------------

    def end_scene(self, time, damage=0.0, flash=0.0, fade=0.0, tint=(1.0, 1.0, 1.0)):
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
        gl.glViewport(0, 0, self.width, self.height)
        gl.glDisable(gl.GL_DEPTH_TEST)
        gl.glDisable(gl.GL_BLEND)
        program = self.post_program
        program.use()
        program.set1i("uScene", 0)
        program.set1f("uTime", time)
        program.set1f("uDamage", damage)
        program.set1f("uFlash", flash)
        program.set1f("uFade", fade)
        program.set3f("uTint", tint)
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.scene_texture)
        self.quad.draw()
        gl.glEnable(gl.GL_DEPTH_TEST)

    # --- HUD -------------------------------------------------------------------

    def draw_hud(self, surface):
        if surface is None:
            return
        flipped = pygame.image.flip(surface, False, True)
        data = pygame.image.tostring(flipped, "RGBA")
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.hud_texture)
        gl.glTexSubImage2D(gl.GL_TEXTURE_2D, 0, 0, 0, self.width, self.height,
                           gl.GL_RGBA, gl.GL_UNSIGNED_BYTE, data)
        gl.glDisable(gl.GL_DEPTH_TEST)
        gl.glEnable(gl.GL_BLEND)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        program = self.hud_program
        program.use()
        program.set1i("uTex", 0)
        self.quad.draw()
        gl.glDisable(gl.GL_BLEND)
        gl.glEnable(gl.GL_DEPTH_TEST)

    # --- Nettoyage --------------------------------------------------------------

    def delete(self):
        self.quad.delete()
        for program in (self.scene_program, self.glow_program,
                        self.post_program, self.hud_program):
            program.delete()
        gl.glDeleteTextures(1, [self.glow_texture])
        gl.glDeleteTextures(1, [self.scene_texture])
        gl.glDeleteTextures(1, [self.hud_texture])
        gl.glDeleteRenderbuffers(1, [self.depth_buffer])
        gl.glDeleteFramebuffers(1, [self.fbo])
