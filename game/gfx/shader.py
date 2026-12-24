"""Compilation et gestion des programmes de shaders OpenGL."""

import numpy as np
import OpenGL.GL as gl


def _compile_shader(shader_type, source):
    shader = gl.glCreateShader(shader_type)
    gl.glShaderSource(shader, source)
    gl.glCompileShader(shader)
    if gl.glGetShaderiv(shader, gl.GL_COMPILE_STATUS) != gl.GL_TRUE:
        log = gl.glGetShaderInfoLog(shader).decode("utf-8", errors="replace")
        gl.glDeleteShader(shader)
        raise RuntimeError("Échec de compilation du shader :\n" + log)
    return shader


class ShaderProgram:
    def __init__(self, vertex_source, fragment_source):
        vertex = _compile_shader(gl.GL_VERTEX_SHADER, vertex_source)
        fragment = _compile_shader(gl.GL_FRAGMENT_SHADER, fragment_source)
        self.program = gl.glCreateProgram()
        gl.glAttachShader(self.program, vertex)
        gl.glAttachShader(self.program, fragment)
        gl.glLinkProgram(self.program)
        gl.glDeleteShader(vertex)
        gl.glDeleteShader(fragment)
        if gl.glGetProgramiv(self.program, gl.GL_LINK_STATUS) != gl.GL_TRUE:
            log = gl.glGetProgramInfoLog(self.program).decode("utf-8", errors="replace")
            raise RuntimeError("Échec de liaison du programme :\n" + log)
        self._locations = {}

    def use(self):
        gl.glUseProgram(self.program)

    def location(self, name):
        if name not in self._locations:
            self._locations[name] = gl.glGetUniformLocation(self.program, name)
        return self._locations[name]

    def set_matrix4(self, name, mat):
        data = np.ascontiguousarray(mat.T, dtype=np.float32)
        gl.glUniformMatrix4fv(self.location(name), 1, gl.GL_FALSE, data)

    def set_matrix3(self, name, mat):
        data = np.ascontiguousarray(mat.T, dtype=np.float32)
        gl.glUniformMatrix3fv(self.location(name), 1, gl.GL_FALSE, data)

    def set3f(self, name, value):
        gl.glUniform3f(self.location(name), float(value[0]), float(value[1]), float(value[2]))

    def set1f(self, name, value):
        gl.glUniform1f(self.location(name), float(value))

    def set1i(self, name, value):
        gl.glUniform1i(self.location(name), int(value))

    def delete(self):
        gl.glDeleteProgram(self.program)
