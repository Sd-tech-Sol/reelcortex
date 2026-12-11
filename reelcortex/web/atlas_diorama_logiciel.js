// Low-resolution depth-buffer renderer for browsers where WebGL is unavailable.
// Uses the same Three.js geometry, world units and camera as the WebGL scene.


export function creerRenduLogiciel(T, canvas){
  const host=canvas.getContext("2d",{alpha:true});
  const off=document.createElement("canvas"), ctx=off.getContext("2d");
  let w=10,h=10, image,z;
  const cache=new WeakMap(), maps=new WeakMap();
  const eye=new T.Vector3(), view=new T.Vector3();
  const light=new T.Vector3(-.42,.8,.43).normalize(), fill=new T.Vector3(.25,.42,-.72).normalize(), normal=new T.Vector3(), a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3();
  const linearToSRGB=v=>Math.min(255,Math.round(255*(v<=.0031308?v*12.92:1.055*Math.pow(v,1/2.4)-.055)));
  function readMap(material){
    const im=material.map?.image;
    if(!im)return null;
    if(!maps.has(im)){
      maps.set(im,{data:im.getContext("2d").getImageData(0,0,im.width,im.height).data,w:im.width,h:im.height});
    }
    return maps.get(im);
  }
  function arrays(scene){
    if(cache.has(scene))return cache.get(scene);
    scene.updateMatrixWorld(true);
    const meshes=[], marks=[];
    scene.traverse(o=>{
      if(o.isSprite || o.isPoints || o.isLine){marks.push(o);return;}
      if(!o.isMesh||!o.material.color)return;
      const g=o.geometry, pos=g.getAttribute("position"), v=g.getAttribute("color"), uv=g.getAttribute("uv"), idx=g.getIndex(), mat=o.material;
      if(!pos)return;
      const point=new Float32Array(pos.count*3), meta=new Float32Array((idx?idx.count:pos.count)/3*3);
      for(let i=0;i<pos.count;i++){
        a.fromBufferAttribute(pos,i).applyMatrix4(o.matrixWorld);
        a.toArray(point,i*3);
      }
      const emm=mat.emissive??new T.Color(0), mult=mat.emissiveIntensity??0;
      let rr=0,gg=0,bb=0;
      for(let i=0,n=idx?idx.count:pos.count;i<n;i+=3){
        const ai=idx?idx.getX(i):i,bi=idx?idx.getX(i+1):i+1, ci=idx?idx.getX(i+2):i+2;
        a.fromArray(point,ai*3);b.fromArray(point,bi*3).sub(a);c.fromArray(point,ci*3).sub(a);normal.crossVectors(b,c).normalize();
        // Cool sky plus an amber bounce near the atelier.
        const s=mat.isMeshBasicMaterial?1:.51+.54*Math.max(0,normal.dot(light))+.19*Math.max(0,normal.dot(fill));
        const warm=(o.position.z>-4.3 && o.position.z<2.8 && Math.abs(o.position.x)<3.70 && o.position.y>.35 && o.position.y<4.6)?1:.0;
        rr=mat.color.r*(s+warm*.085)+(emm.r*mult*.89);gg=mat.color.g*s+(emm.g*mult*.89);bb=mat.color.b*(s-warm*.08)+(emm.b*mult*.89);
        if(v){rr*=v.getX(ai);gg*=v.getY(ai);bb*=v.getZ(ai);}
        meta[i]=linearToSRGB(rr);meta[i+1]=linearToSRGB(gg);meta[i+2]=linearToSRGB(bb);
      }
      meshes.push({point, meta, idx:idx?.array, uv:uv?.array, map:readMap(mat), double:mat.side===T.DoubleSide,count:idx?idx.count:pos.count,
        cameraVerts:new Float32Array(pos.count*3)});
    });
    const ret={meshes,marks};cache.set(scene,ret);return ret;
  }
  function size(W,H){
    host.canvas.width=W;host.canvas.height=H;
    const sc=Math.min(1,820/W,590/H);
    w=Math.max(1,Math.round(W*sc));h=Math.max(1,Math.round(H*sc));
    off.width=w;off.height=h;image=ctx.createImageData(w,h);z=new Float32Array(w*h);
  }
  function screen(x,y,d,p){
    return [(x*p[0]/d-p[8]+1)*w*.5,(1-y*p[5]/d+p[9])*h*.5,1/d];
  }
  function clip(vertices){
    const clipped=[];
    let old=vertices[vertices.length-1];for(const v of vertices){
      if((old[2]>=.066)!==(v[2]>=.066)){
        const f=(.066-old[2])/(v[2]-old[2]);
        clipped.push([old[0]+(v[0]-old[0])*f,old[1]+(v[1]-old[1])*f,.066,old[3]+(v[3]-old[3])*f,old[4]+(v[4]-old[4])*f]);
      }
      if(v[2]>=.066)clipped.push(v);old=v;
    }
    return clipped;
  }
  function tri(A,B,C,color,im,uv){
    const [ax,ay,az]=A,[bx,by,bz]=B,[cx,cy,cz]=C;
    const u0=by-cy,v0=cx-bx,u1=cy-ay,v1=ax-cx;
    const area=u0*(ax-cx)+v0*(ay-cy);
    if(Math.abs(area)<.05)return;
    const minX=Math.max(0,Math.ceil(Math.min(ax,bx,cx)-.1)),maxX=Math.min(w-1,Math.floor(Math.max(ax,bx,cx)+.1));
    const minY=Math.max(0,Math.ceil(Math.min(ay,by,cy)-.1)),maxY=Math.min(h-1,Math.floor(Math.max(ay,by,cy)+.1));
    if(minX>maxX||minY>maxY)return;
    const ia=1/area, sx0=u0*ia,sx1=u1*ia,sy0=v0*ia,sy1=v1*ia;
    const data=image.data, [red,green,blue]=color;
    for(let y=minY;y<=maxY;y++){
      let i=y*w+minX,t0=(minX-cx)*sx0+(y-cy)*sy0,t1=(minX-cx)*sx1+(y-cy)*sy1;
      for(let x=minX;x<=maxX;x++,i++,t0+=sx0,t1+=sx1){
        const t2=1-t0-t1;
        if(t0<-.003||t1<-.003||t2<-.003)continue;
        const z0=t0*az,z1=t1*bz,z2=t2*cz,depth=z0+z1+z2;
        if(depth<=z[i])continue;
        z[i]=depth;
        const k=i*4;
        if(im){
          let u=(z0*uv[0]+z1*uv[2]+z2*uv[4])/depth,v=(z0*uv[1]+z1*uv[3]+z2*uv[5])/depth;
          const s=(Math.max(0,Math.min(im.w-1,Math.floor(u*im.w)))+im.w*Math.max(0,Math.min(im.h-1,Math.floor((1-v)*im.h))))*4;
          data[k]=im.data[s]*red/236;data[k+1]=im.data[s+1]*green/236;data[k+2]=im.data[s+2]*blue/236;
        }else{data[k]=red;data[k+1]=green;data[k+2]=blue;}
        data[k+3]=255;
      }
    }
  }
  function polygons(scene,cam){
    const {meshes,marks}=arrays(scene), p=cam.projectionMatrix.elements,q=cam.matrixWorldInverse.elements;
    image.data.fill(0);z.fill(0);
    for(const g of meshes){
      const {point,meta,idx,uv,map,cameraVerts:cv}=g;
      for(let i=0;i<point.length;i+=3){
        const x=point[i], y=point[i+1], d=point[i+2];
        cv[i]=q[0]*x+q[4]*y+q[8]*d+q[12];cv[i+1]=q[1]*x+q[5]*y+q[9]*d+q[13];cv[i+2]=-(q[2]*x+q[6]*y+q[10]*d+q[14]);
      }
      for(let k=0;k<g.count;k+=3){
        const ai=idx?idx[k]:k,bi=idx?idx[k+1]:k+1,ci=idx?idx[k+2]:k+2;
        const i=ai*3,j=bi*3,l=ci*3;
        if(cv[i+2]<.066&&cv[j+2]<.066&&cv[l+2]<.066)continue;
        const col=meta.subarray(k,k+3);
        if(cv[i+2]>.066&&cv[j+2]>.066&&cv[l+2]>.066){
          const A=screen(cv[i],cv[i+1],cv[i+2],p),B=screen(cv[j],cv[j+1],cv[j+2],p),C=screen(cv[l],cv[l+1],cv[l+2],p);
          if(!g.double&&(B[0]-A[0])*(C[1]-A[1])>(B[1]-A[1])*(C[0]-A[0]))continue;
          tri(A,B,C,col,map,map&&uv?[uv[ai*2],uv[ai*2+1],uv[bi*2],uv[bi*2+1],uv[ci*2],uv[ci*2+1]]:[0,0,0,0,0,0]);
        }else{
          const vertices=[ai,bi,ci].map(ii=>[cv[ii*3],cv[ii*3+1],cv[ii*3+2],uv?.[ii*2]??0,uv?.[ii*2+1]??0]);
          const pts=clip(vertices);
          for(let j=2;j<pts.length;j++){
            const D=pts[0],E=pts[j-1],F=pts[j];
            const A=screen(...D.slice(0,3),p),B=screen(...E.slice(0,3),p),C=screen(...F.slice(0,3),p);
            if(!g.double&&(B[0]-A[0])*(C[1]-A[1])>(B[1]-A[1])*(C[0]-A[0]))continue;
            tri(A,B,C,col,map,[...D.slice(3),...E.slice(3),...F.slice(3)]);
          }
        }
      }
    }
    ctx.putImageData(image,0,0);
    return marks;
  }
  function project(v,cam){eye.copy(v).applyMatrix4(cam.matrixWorldInverse);return eye.z<-.066?screen(eye.x,eye.y,-eye.z,cam.projectionMatrix.elements):null;}
  function render(scene,cam){
    const W=host.canvas.width,H=host.canvas.height;
    host.clearRect(0,0,W,H);host.save();host.scale(W/w,H/h);
    const marks=polygons(scene,cam);
    host.drawImage(off,0,0);
    for(const obj of marks){
      if(obj.isSprite){
        const p=project(obj.getWorldPosition(view),cam);
        if(!p)continue;
        const [x,y,d]=p, si=Math.max(1,obj.scale.x*d*w*.5);
        const px=Math.round(x),py=Math.round(y);
        if(x<0||x>=w||y<0||y>=h||z[px+py*w]>d+.055)continue;
        const g=host.createRadialGradient(x,y,0,x,y,si*.67);
        g.addColorStop(0,"rgba(255,215,155,"+(obj.material.opacity*.73)+")");g.addColorStop(.37,"rgba(255,168,95,"+(obj.material.opacity*.26)+")");g.addColorStop(1,"rgba(255,164,85,0)");
        host.fillStyle=g;host.fillRect(x-si,y-si,2*si,2*si);
      }else if(obj.isLine || obj.isPoints){
        const p=obj.geometry.getAttribute("position");
        const dots=obj.isPoints;host.fillStyle=dots?"#a3c4b255":"#a3c4b24d";
        for(let i=0;i<p.count;i++){
          view.fromBufferAttribute(p,i).applyMatrix4(obj.matrixWorld);
          const k=project(view,cam);
          if(!k)continue;const [x,y,d]=k,ix=Math.round(x),iy=Math.round(y);
          if(ix<0||ix>=w||iy<0||iy>=h||z[ix+iy*w]>d+.001)continue;
          host.fillRect(x,y,dots?1.1:1.6,dots?1.1:1.6);
        }
      }
    }
    host.restore();
  }
  return {capabilities:{getMaxAnisotropy:()=>1},getPixelRatio:()=>1,setSize:size,renderSoftware:render};
}
