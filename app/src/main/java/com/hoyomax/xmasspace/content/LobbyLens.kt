package com.hoyomax.xmasspace.content

import android.opengl.EGL14.*
import android.opengl.GLES30.*
import android.os.Handler
import android.os.HandlerThread
import android.os.Looper
import android.util.Log
import android.view.Surface
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.ecs.video.VideoDimensionMode
import com.pico.spatial.core.math.*
import kotlin.math.abs

/** AirHoops ButtonLens. The two eye images share a single presentation.
 * The PBR body remains in place until the first successful buffer swap. */
internal class LobbyLens private constructor(
    private val face:Entity, plane:MeshResource, w:Float, h:Float, selected:Boolean,
    source:String, private val target:SurfaceRenderTexture, private val surface:Surface
){
    private val layer=Entity()
    private val pose=floatArrayOf(0f,0f,0f,0f,0f,0f,w,h,if(selected)1f else 0f,1f)
    private val glass=LensRenderer(surface,source)
    private val thread=HandlerThread("AirHoopsLens")
    private val queue:Handler
    private var next=0L
    private var closed=false
    @Volatile private var pending=false
    @Volatile private var ready=false
    @Volatile private var failed=false

    init{
        val mat=VideoMaterial(BlendingMode.TRANSPARENT,VideoDimensionMode.SIDE_BY_SIDE,
            MaterialCullingMode.NONE,Color4(0f,0f,0f,0f))
        mat.setDepthWrite(false)
        mat.bindSurfaceRenderTexture(target)
        layer.components.set(TransformComponent().apply{setPosition(Vector3(0f,0f,-.004f))})
        layer.components.set(VideoComponent(plane,mat))
        layer.uiOrder(-.009f)
        face.addChild(layer)
        thread.start()
        queue=Handler(thread.looper)
    }

    fun update(stage:Entity,eye:Vector3,q:Quat):Boolean{
        val now=java.lang.System.nanoTime()
        if(closed || !face.enabledInHierarchy)return false
        if(failed){layer.enabled=false;return false}
        if(pending || now<next)return ready
        next=now+33_000_000L
        val p=face.convertPositionFrom(eye,stage)
        val x=face.convertPositionFrom(Vector3(eye.x+.032f*(1f-2f*(q.y*q.y+q.z*q.z)),
            eye.y+.064f*(q.x*q.y+q.w*q.z),eye.z+.064f*(q.x*q.z-q.w*q.y)),stage)
        if(ready && abs(p.x-pose[0])+abs(p.y-pose[1])+abs(p.z-pose[2])<=.003f &&
            abs(x.x-p.x-pose[3])+abs(x.y-p.y-pose[4])+abs(x.z-p.z-pose[5])<=.001f)return true
        pose[0]=p.x;pose[1]=p.y;pose[2]=p.z
        pose[3]=x.x-p.x;pose[4]=x.y-p.y;pose[5]=x.z-p.z
        val data=pose.copyOf()
        pending=true
        queue.post {
            try{glass.draw(data);ready=true}
            catch(e:Exception){
                failed=true
                Log.w("XmasSpace","Glass unavailable, using PBR lens",e)
            }finally{pending=false}
        }
        return ready
    }

    fun close(){
        if(closed)return
        closed=true
        layer.enabled=false
        queue.post{
            glass.close()
            surface.release()
            Handler(Looper.getMainLooper()).post{target.close()}
            thread.quitSafely()
        }
    }
    companion object {
        fun create(face:Entity,plane:MeshResource,w:Float,h:Float,selected:Boolean,source:String):LobbyLens?{
            var target:SurfaceRenderTexture?=null
            var surface:Surface?=null
            return try{
                target=SurfaceRenderTexture(if(selected)1152 else 1536,152,3)
                target.toGlobal()
                surface=checkNotNull(target.acquireSurface())
                LobbyLens(face,plane,w,h,selected,source,target,surface)
            }catch(e:Exception){
                surface?.release();target?.close()
                Log.w("XmasSpace","Using PBR glass",e)
                null
            }
        }
    }
}

/** EGL is confined to the producer thread. No Stage transforms are touched there. */
private class LensRenderer(private val surface:Surface,private val source:String){
    private var display=EGL_NO_DISPLAY
    private var window=EGL_NO_SURFACE
    private var context=EGL_NO_CONTEXT
    private var program=0
    private var eye=0
    private var baseline=0
    private var shape=0
    private fun shader(kind:Int,text:String):Int{
        val id=glCreateShader(kind)
        glShaderSource(id,text)
        glCompileShader(id)
        val ok=IntArray(1)
        glGetShaderiv(id,GL_COMPILE_STATUS,ok,0)
        check(ok[0]!=0){glGetShaderInfoLog(id)}
        return id
    }
    private fun open(){
        display=eglGetDisplay(EGL_DEFAULT_DISPLAY)
        check(eglInitialize(display,IntArray(2),0,IntArray(2),0))
        val spec=intArrayOf(EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,
            EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RENDERABLE_TYPE,0x40,EGL_NONE)
        val configs=arrayOfNulls<android.opengl.EGLConfig>(1)
        check(eglChooseConfig(display,spec,0,configs,0,1,IntArray(1),0))
        val config=checkNotNull(configs[0])
        context=eglCreateContext(display,config,EGL_NO_CONTEXT,intArrayOf(EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE),0)
        check(context!=EGL_NO_CONTEXT)
        window=eglCreateWindowSurface(display,config,surface,intArrayOf(EGL_NONE),0)
        check(window!=EGL_NO_SURFACE && eglMakeCurrent(display,window,window,context))
        val sizes=IntArray(2)
        check(eglQuerySurface(display,window,EGL_WIDTH,sizes,0))
        check(eglQuerySurface(display,window,EGL_HEIGHT,sizes,1))
        glViewport(0,0,sizes[0],sizes[1])
        val vertex="#version 300 es\nout vec2 uv;void main(){"+
            "uv=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(uv*2.-1.,0.,1.);}"
        program=glCreateProgram()
        for(id in intArrayOf(shader(GL_VERTEX_SHADER,vertex),shader(GL_FRAGMENT_SHADER,source))){
            glAttachShader(program,id);glDeleteShader(id)
        }
        glLinkProgram(program)
        glGetProgramiv(program,GL_LINK_STATUS,sizes,0)
        check(sizes[0]!=0){glGetProgramInfoLog(program)}
        glUseProgram(program)
        eye=glGetUniformLocation(program,"eye")
        baseline=glGetUniformLocation(program,"baseline")
        shape=glGetUniformLocation(program,"shape")
    }
    fun draw(data:FloatArray){
        if(program==0)open()
        glUniform3fv(eye,1,data,0)
        glUniform3fv(baseline,1,data,3)
        glUniform4fv(shape,1,data,6)
        glDrawArrays(GL_TRIANGLES,0,3)
        check(glGetError()==GL_NO_ERROR && eglSwapBuffers(display,window))
    }
    fun close(){
        if(display==EGL_NO_DISPLAY)return
        if(program!=0)glDeleteProgram(program)
        eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)
        if(window!=EGL_NO_SURFACE)eglDestroySurface(display,window)
        if(context!=EGL_NO_CONTEXT)eglDestroyContext(display,context)
        eglTerminate(display)
        eglReleaseThread()
    }
}
