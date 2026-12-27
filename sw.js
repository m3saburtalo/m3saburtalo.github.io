const C="m3-guide-v4";
const CORE=["./","./manifest.webmanifest","./icon-192.png","./icon-512.png","./apple-touch-icon.png","./loc.webp","./agro.webp","./metro.webp","./bins.webp","./door.webp","./building7.jpg","./entrance2.jpg"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()));});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener("fetch",e=>{
  const r=e.request;if(r.method!=="GET")return;
  const u=new URL(r.url);if(u.origin!==location.origin||u.pathname.endsWith("notice.json")||u.pathname.endsWith("tokens.json"))return;
  if(r.mode==="navigate"){
    e.respondWith((async()=>{
      const c=await caches.open(C);
      try{
        const net=fetch(r);
        const res=await Promise.race([net,new Promise((_,j)=>setTimeout(()=>j(0),4000))]);
        if(res&&res.ok){c.put("./",res.clone());}
        return res;
      }catch(x){
        const hit=await c.match("./");
        if(hit)return hit;
        return fetch(r);
      }
    })());
    return;
  }
  e.respondWith(caches.match(r).then(h=>h||fetch(r).then(res=>{if(res.ok){const cl=res.clone();caches.open(C).then(c=>c.put(r,cl));}return res;})));
});
