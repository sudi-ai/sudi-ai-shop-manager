// V2.3 multi-model controls and asynchronous task refresh.
(()=>{
  const row=document.querySelector('.parameter-row');
  if(row){
    row.insertAdjacentHTML('beforeend','<label>生成模式<select id="generationMode"><option value="fast">快速生成</option><option value="standard" selected>标准生成</option><option value="commercial">高清商业</option></select></label><label>AI服务<select id="generationProvider" disabled><option value="seedream" selected>火山 Seedream（固定）</option></select></label>');
  }
  const originalFetch=window.fetch.bind(window);
  window.fetch=(input,options={})=>{
    const isGenerate=String(input).startsWith('/api/generate');
    if(isGenerate&&options.body){
      try{
        const payload=JSON.parse(options.body);
        payload.mode=document.querySelector('#generationMode')?.value||'standard';
        payload.provider='seedream';
        options={...options,body:JSON.stringify(payload)};
      }catch(_){}
      document.dispatchEvent(new CustomEvent('sudi-generation-submitting'));
    }
    const request=originalFetch(input,options);
    if(!isGenerate)return request;
    return request.then(response=>{
      response.clone().json().then(result=>{
        document.dispatchEvent(new CustomEvent(response.ok?'sudi-task-created':'sudi-generation-error',{detail:result}));
      }).catch(()=>document.dispatchEvent(new CustomEvent('sudi-generation-error',{detail:{error:'任务提交失败'}})));
      return response;
    });
  };
  document.addEventListener('sudi-access-ready',event=>{
    if(document.querySelector('#generationProvider'))document.querySelector('#generationProvider').value='seedream';
  });
  if(window.sudiAccess?.ready&&document.querySelector('#generationProvider'))document.querySelector('#generationProvider').value='seedream';
  setInterval(()=>{try{if(typeof state!=='undefined'&&state?.tasks?.some(task=>['pending','running'].includes(task.status)))refresh();}catch(_){}},3000);
})();
