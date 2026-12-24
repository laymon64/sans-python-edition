"""Mesh OpenGL : VAO/VBO/EBO et dessin."""

import numpy as np
import OpenGL.GL as gl


class Mesh:
    """Vertices entrelacés : position (3) + normale optionnelle (3)."""

    def __init__(self, vertices, indices, floats_per_vertex=6):
        self.floats_per_vertex = floats_per_vertex
        self.count = len(indices)
        data = np.ascontiguousarray(vertices, dtype=np.float32)
        index_data = np.ascontiguousarray(indices, dtype=np.uint32)

        self.vao = gl.glGenVertexArrays(1)
        self.vbo = gl.glGenBuffers(1)
        self.ebo = gl.glGenBuffers(1)

        gl.glBindVertexArray(self.vao)
        gl.glBindBuffer(gl.GL_ARRAY_BUFFER, self.vbo)
        gl.glBufferData(gl.GL_ARRAY_BUFFER, data.nbytes, data, gl.GL_STATIC_DRAW)

        stride = floats_per_vertex * 4
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(0, 3, gl.GL_FLOAT, gl.GL_FALSE, stride, 0)
        if floats_per_vertex == 6:
            gl.glEnableVertexAttribArray(1)
            gl.glVertexAttribPointer(1, 3, gl.GL_FLOAT, gl.GL_FALSE, stride, 12)

        gl.glBindBuffer(gl.GL_ELEMENT_ARRAY_BUFFER, self.ebo)
        gl.glBufferData(gl.GL_ELEMENT_ARRAY_BUFFER, index_data.nbytes, index_data,
                        gl.GL_STATIC_DRAW)
        gl.glBindVertexArray(0)

    def draw(self):
        gl.glBindVertexArray(self.vao)
        gl.glDrawElements(gl.GL_TRIANGLES, self.count, gl.GL_UNSIGNED_INT, None)
        gl.glBindVertexArray(0)

    def delete(self):
        gl.glDeleteBuffers(1, [self.vbo])
        gl.glDeleteBuffers(1, [self.ebo])
        gl.glDeleteVertexArrays(1, [self.vao])
