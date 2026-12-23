// Counts pixels that flash as each model turns in tiny steps, at real card size, drawn at 1x, 1.5x and 2x (KEV-553).
// The Blender check (blender/check_flicker.py) only finds overlapping layers; this also sees detail thinner than a pixel.
//   EV="$(cat scripts/measure-flash.js)" node scripts/shot-scene.mjs 9341 /tmp/x.png http://localhost:4399/dev/models#slate 1280 960 1
(async()=>{
const {THREE,renderer,scene,controls}=__models; const M=await import('/src/scenes/models.ts');
renderer.setAnimationLoop(null);
const SC={STILL_CAMERA:6.4,CINEMA_CAMERA:2.75,DRONE:4.1,PLASMA_LIGHT:3,TELEPHOTO:6.4,SLATE:4.6,SPEAKER:4.3,SEWING_MACHINE:4.3,BIKE_COMPUTER:9.6,PORTAFILTER:6.4,PI_BOARD:14,SHEARS:5.4,TERMINAL:3.5,HEADSET:6.1,MONITOR:2.6,CLIPBOARD:3.5,SCANNER:3.3,PHONE:8.1};
const YAW={CINEMA_CAMERA:Math.PI/2,TELEPHOTO:-Math.PI/2};
scene.traverse(o=>{if(o.isGroup&&o.parent===scene)o.visible=false});
const W=702,H=562; renderer.setPixelRatio(1); renderer.setSize(W,H,false);
const gl=renderer.getContext(); const cam=new THREE.PerspectiveCamera(32,W/H,0.1,100);
const dist=11.5, dir=new THREE.Vector3(0,Math.sin(.9),Math.cos(.9));
cam.position.copy(dir).multiplyScalar(dist); cam.lookAt(0,0.2,0);
const shot=(near,far)=>{cam.near=near;cam.far=far;cam.updateProjectionMatrix();renderer.render(scene,cam);const b=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b);return b};
const lum=(b,i)=>.3*b[i]+.59*b[i+1]+.11*b[i+2];
const res=[];
for(const k of Object.keys(SC)){
 const g=await M.loadModel(M[k]); const h=new THREE.Group(); h.add(g); scene.add(h); g.scale.setScalar(SC[k]); g.rotation.y=YAW[k]||0;
 const bb=new THREE.Box3().setFromObject(h); g.position.y-=bb.min.y; h.updateMatrixWorld(true);
 const c2=self.__c2||(self.__c2=Object.assign(document.createElement('canvas'),{width:W,height:H})),cx=c2.getContext('2d',{willReadFrequently:true});
 const ss=(q)=>{const w=Math.round(W*q),hh=Math.round(H*q);if(renderer.domElement.width!==w)renderer.setSize(w,hh,false);cam.near=3;cam.far=30;cam.updateProjectionMatrix();renderer.render(scene,cam);cx.drawImage(renderer.domElement,0,0,W,H);const b=cx.getImageData(0,0,W,H).data;const o=new Float32Array(W*H);for(let i=0;i<W*H;i++)o[i]=lum(b,i*4);return o};
 const run=(q)=>{const A=[];for(let i=0;i<6;i++){h.rotation.y=(i-3)*0.0012+0.0003;h.updateMatrixWorld(true);A.push(ss(q))}let n=0;for(let f=1;f<5;f++)for(let i=0;i<W*H;i++){const a=A[f-1][i],b=A[f][i],c=A[f+1][i];if((b-a)*(b-c)>0&&Math.min(Math.abs(b-a),Math.abs(b-c))>16)n++}return n};
 res.push([k,'1x',run(1),'1.5x',run(1.5),'2x',run(2)].join(' '));
 scene.remove(h);
}
return res;
})()
