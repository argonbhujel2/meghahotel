const CACHE="megha-rider-v2";
self.addEventListener("install",e=>e.waitUntil(self.skipWaiting()));
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("push",e=>{let d={title:"Megha Hotel",body:"New delivery update.",url:"/rider/",tag:"megha-rider"};try{if(e.data)d=Object.assign(d,e.data.json());}catch(_){}e.waitUntil(self.registration.showNotification(d.title,{body:d.body,icon:"/static/icons/icon-192.png",badge:"/static/icons/icon-192.png",tag:d.tag,renotify:true,silent:false,vibrate:[180,80,180],data:{url:d.url||"/rider/"}}));});
self.addEventListener("notificationclick",e=>{e.notification.close();let u=new URL(e.notification.data&&e.notification.data.url||"/rider/",self.location.origin).href;e.waitUntil(clients.matchAll({type:"window",includeUncontrolled:true}).then(a=>{for(const c of a){if(c.url===u)return c.focus();}return clients.openWindow(u);}));});
