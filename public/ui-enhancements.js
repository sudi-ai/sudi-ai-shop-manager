(()=>{
  const settings=document.getElementById('settingsModal');
  const lightbox=document.getElementById('imageLightbox');
  const big=document.getElementById('lightboxImage');
  let zoom=1,currentImages=[],currentIndex=0;

  const enhanceOutputs=()=>document.querySelectorAll('.output img').forEach(img=>{
    img.title='点击放大查看细节';
    img.alt=img.alt||'生成结果（点击放大）';
    if(!img.parentElement.querySelector('.view-output')){
      const button=document.createElement('button');button.type='button';button.className='view-output';button.textContent='查图';button.setAttribute('aria-label','放大查看这张图片');img.insertAdjacentElement('afterend',button);
    }
  });
  new MutationObserver(enhanceOutputs).observe(document.getElementById('taskList'),{childList:true,subtree:true});
  enhanceOutputs();

  const setZoom=value=>{
    zoom=Math.max(.25,Math.min(4,value));
    big.style.width=(big.naturalWidth*zoom)+'px';
    document.getElementById('zoomReset').textContent=Math.round(zoom*100)+'%';
  };

  async function loadProviders(){
    const box=document.getElementById('providerCards');
    if(!window.sudiAccess?.isAdmin){
      box.innerHTML='<div class="user-settings-message"><b>AI 服务由系统自动管理</b><br>生成任务会根据速度、质量和任务类型自动选择合适模型。普通用户无需配置 API 或切换 Provider。</div>';
      return;
    }
    try{
      const response=await fetch('/api/providers');
      const status=await response.json();
      const active=status.active_generation;
      const seedream=status.seedream||{};
      const cards=[
        {id:'aliyun',name:'阿里云百炼',model:status.aliyun?.model||'-',ready:Boolean(status.aliyun?.configured),note:'商品识别与备用生图通道'},
        {id:'seedream',name:'豆包 Seedream',model:seedream.model||'-',ready:Boolean(seedream.connected),note:seedream.connected?'火山方舟图片生成通道已连接':(seedream.error||'待配置火山方舟 API Key')},
        {id:'tencent',name:'腾讯云 WAND 换装',model:status.tencent?.model||'-',ready:Boolean(status.tencent?.configured),note:status.tencent?.role||'接口预留'},
        {id:'nano_banana',name:'Nano Banana',model:status.nano_banana?.model||'-',ready:Boolean(status.nano_banana?.configured),note:status.nano_banana?.error||'接口预留'}
      ];
      box.innerHTML=cards.map(item=>`<article class="provider-card ${active===item.id?'active-provider':''}">
        <h3>${item.name}</h3><p>${item.model} · ${item.note}</p>
        <span class="provider-badge ${item.ready?'ready':'pending'}">${item.ready?'🟢 已连接':'待接入'}</span>
        ${item.id==='seedream'?'<button type="button" class="ghost mini provider-test" data-provider="seedream">测试连接</button>':''}
      </article>`).join('');
      const testButton=box.querySelector('[data-provider="seedream"]');
      if(testButton)testButton.onclick=testSeedream;
      await loadAdminStats(box);
    }catch(error){
      box.innerHTML='<p class="empty">接口状态读取失败，请确认服务正在运行。</p>';
    }
  }

  async function loadAdminStats(box){
    try{
      const response=await fetch('/api/admin/ai-stats');
      if(!response.ok)return;
      const stats=await response.json();
      const totals=stats.totals||{};
      box.insertAdjacentHTML('afterend',`<section class="admin-summary" data-admin-summary>
        <h3>成本统计与 API 配置</h3>
        <div class="admin-summary-grid">
          <span>调用次数<br><b>${Number(totals.calls||0)}</b></span>
          <span>累计成本<br><b>¥${Number(totals.cost||0).toFixed(2)}</b></span>
          <span>失败率<br><b>${(Number(totals.failure_rate||0)*100).toFixed(1)}%</b></span>
        </div>
        <p>API Key 仅由服务端环境变量管理，页面不会读取或显示密钥。</p>
      </section>`);
    }catch(_){}
  }

  async function testSeedream(event){
    const button=event.currentTarget;
    button.disabled=true;
    button.textContent='测试中…';
    try{
      const response=await fetch('/api/providers/seedream/test',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
      const result=await response.json();
      if(!response.ok||!result.connected)throw new Error(result.error||'连接失败');
      await loadProviders();
      window.alert(`Seedream 连接成功\n模型：${result.model}`);
    }catch(error){
      window.alert(`Seedream 连接失败：${error.message}`);
      button.disabled=false;
      button.textContent='测试连接';
    }
  }

  async function showSettings(){
    document.querySelector('[data-admin-summary]')?.remove();
    document.getElementById('settingsTitle').textContent=window.sudiAccess?.isAdmin?'系统设置 · 模型与接口管理':'系统设置';
    settings.querySelector('.sub').textContent=window.sudiAccess?.isAdmin?'管理模型状态、连接检测与成本统计。API Key 始终保存在服务端。':'AI 模型由系统自动选择，无需手动配置。';
    settings.querySelector('.eyebrow').textContent=window.sudiAccess?.isAdmin?'管理员 · 模型中心':'个人设置';
    settings.querySelector('.settings-note').hidden=!window.sudiAccess?.isAdmin;
    settings.hidden=false;
    document.body.style.overflow='hidden';
    await loadProviders();
  }
  function closeSettings(){settings.hidden=true;document.body.style.overflow='';}
  function showImage(img){
    if(!img)return;const task=img.closest('.task');currentImages=[...(task||document).querySelectorAll('.output img')];currentIndex=Math.max(0,currentImages.indexOf(img));
    big.src=img.src;big.alt=img.alt||'生成结果大图';
    document.getElementById('lightboxTitle').textContent=img.alt||'生成结果';
    document.getElementById('openOriginal').href=img.src;
    document.getElementById('lightboxCounter').textContent=`${currentIndex+1}/${currentImages.length}`;
    document.getElementById('lightboxPrev').disabled=currentImages.length<2;
    document.getElementById('lightboxNext').disabled=currentImages.length<2;
    lightbox.hidden=false;document.body.style.overflow='hidden';
    big.onload=()=>setZoom(Math.min(1,(window.innerHeight-130)/big.naturalHeight,(window.innerWidth-90)/big.naturalWidth));
  }
  function moveImage(step){if(!currentImages.length)return;currentIndex=(currentIndex+step+currentImages.length)%currentImages.length;showImage(currentImages[currentIndex]);}
  function closeImage(){lightbox.hidden=true;big.src='';document.body.style.overflow='';}

  document.getElementById('openSettings').onclick=showSettings;
  document.querySelectorAll('[data-close-settings]').forEach(item=>item.onclick=closeSettings);
  document.querySelectorAll('[data-close-lightbox]').forEach(item=>item.onclick=closeImage);
  document.getElementById('zoomIn').onclick=()=>setZoom(zoom+.25);
  document.getElementById('zoomOut').onclick=()=>setZoom(zoom-.25);
  document.getElementById('zoomReset').onclick=()=>setZoom(1);
  document.getElementById('lightboxPrev').onclick=()=>moveImage(-1);
  document.getElementById('lightboxNext').onclick=()=>moveImage(1);
  document.getElementById('lightboxCanvas').onwheel=event=>{event.preventDefault();setZoom(zoom+(event.deltaY<0?.15:-.15));};
  document.addEventListener('click',event=>{const output=event.target.closest('.output');if(event.target.matches('.output img')||event.target.matches('.view-output'))showImage(output?.querySelector('img'));});
  document.addEventListener('keydown',event=>{
    if(event.key==='Escape'){if(!lightbox.hidden)closeImage();else if(!settings.hidden)closeSettings();}
    if(!lightbox.hidden&&(event.key==='+'||event.key==='='))setZoom(zoom+.25);
    if(!lightbox.hidden&&event.key==='-')setZoom(zoom-.25);
    if(!lightbox.hidden&&event.key==='ArrowLeft')moveImage(-1);
    if(!lightbox.hidden&&event.key==='ArrowRight')moveImage(1);
  });
})();
