/* Megha Hotel signature instrumental notification sound. */
(function(){
  "use strict";
  var ctx=null, unlocked=false, lastPlayed=0;
  function audio(){var C=window.AudioContext||window.webkitAudioContext;if(!C)return null;if(!ctx)ctx=new C();return ctx;}
  function chime(){
    var a=audio();if(!a)return false;
    if(a.state==="suspended")a.resume();
    var now=a.currentTime;
    // Original four-note Megha motif: warm, rising, bell-like instrumental tones.
    var notes=[523.25,659.25,783.99,1046.5], starts=[0,.105,.215,.34], lengths=[.22,.24,.27,.42];
    notes.forEach(function(freq,i){
      var t=now+starts[i], osc=a.createOscillator(), overtone=a.createOscillator(), gain=a.createGain(), air=a.createGain();
      osc.type="sine";osc.frequency.setValueAtTime(freq,t);
      overtone.type="triangle";overtone.frequency.setValueAtTime(freq*2.01,t);
      gain.gain.setValueAtTime(.0001,t);gain.gain.exponentialRampToValueAtTime(i===3?.105:.075,t+.018);gain.gain.exponentialRampToValueAtTime(.0001,t+lengths[i]);
      air.gain.setValueAtTime(.0001,t);air.gain.exponentialRampToValueAtTime(.018,t+.012);air.gain.exponentialRampToValueAtTime(.0001,t+lengths[i]*.72);
      osc.connect(gain);overtone.connect(air);gain.connect(a.destination);air.connect(a.destination);
      osc.start(t);overtone.start(t);osc.stop(t+lengths[i]+.03);overtone.stop(t+lengths[i]+.03);
    });
    return true;
  }
  window.MeghaSound={
    unlock:function(){var a=audio();if(!a)return false;unlocked=true;if(a.state==="suspended")a.resume();chime();return true;},
    play:function(){var now=Date.now();if(!unlocked||now-lastPlayed<900)return;lastPlayed=now;chime();}
  };
  navigator.serviceWorker&&navigator.serviceWorker.addEventListener("message",function(e){
    if(e.data&&e.data.type==="MEGHA_PUSH_RECEIVED"){var audience=e.data.audience,body=document.body,allowed=(audience==="admin"&&body.classList.contains("admin-body"))||(audience==="rider"&&body.classList.contains("rider-body"))||(audience==="customer"&&!!body.dataset.trackingToken);if(allowed)window.MeghaSound.play();}
  });
})();