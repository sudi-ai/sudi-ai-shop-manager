(()=>{
  const input=document.querySelector('#referenceFile'),button=document.querySelector('#analyzeReference'),result=document.querySelector('#referenceResult'),type=document.querySelector('#referenceType'),label=document.querySelector('#referenceFileLabel'),preview=document.querySelector('#referenceUploadPreview');
  if(!input||!button)return;
  let selected=[];
  const escape=value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  function sync(){const transfer=new DataTransfer();selected.forEach(file=>transfer.items.add(file));input.files=transfer.files;label.textContent=selected.length?`已选择 ${selected.length}/10 张，可继续添加`:'选择竞品参考图（最多10张）';preview.hidden=!selected.length;preview.innerHTML=selected.map((file,index)=>`<article><img src="${URL.createObjectURL(file)}" alt="竞品参考图${index+1}"><button type="button" data-remove-reference="${index}">×</button><b>${index+1}. ${escape(file.name)}</b></article>`).join('')}
  input.onchange=()=>{for(const file of input.files){if(!file.type.startsWith('image/'))continue;if(!selected.some(item=>item.name===file.name&&item.size===file.size))selected.push(file)}if(selected.length>10){selected=selected.slice(0,10);alert('最多保留10张竞品参考图')}sync()};
  preview.onclick=event=>{const remove=event.target.closest('[data-remove-reference]');if(remove){selected.splice(Number(remove.dataset.removeReference),1);sync()}};
  async function contactSheet(files){
    const bitmaps=[];for(const file of files)bitmaps.push(await createImageBitmap(file));
    const columns=files.length<=4?2:files.length<=9?3:4,cell=400,rows=Math.ceil(files.length/columns),canvas=document.createElement('canvas');canvas.width=columns*cell;canvas.height=rows*cell;
    const context=canvas.getContext('2d');context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);
    bitmaps.forEach((bitmap,index)=>{const scale=Math.min((cell-24)/bitmap.width,(cell-42)/bitmap.height),width=bitmap.width*scale,height=bitmap.height*scale,x=(index%columns)*cell+(cell-width)/2,y=Math.floor(index/columns)*cell+28+(cell-28-height)/2;context.drawImage(bitmap,x,y,width,height);context.fillStyle='#111';context.font='bold 18px sans-serif';context.fillText(`参考图 ${index+1}`,index%columns*cell+12,22);bitmap.close?.()});
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.78));const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.onerror=reject;reader.readAsDataURL(blob)});return {type:'image/jpeg',data};
  }
  function showApplied(templateName='竞品详情页模板'){
    let notice=document.querySelector('#appliedTemplateNotice');if(!notice){notice=document.createElement('div');notice.id='appliedTemplateNotice';notice.className='applied-template-notice';document.querySelector('#studio .section-title')?.insertAdjacentElement('afterend',notice)}
    notice.innerHTML=`<b>✓ 已应用默认详情页模板</b><span>${escape(templateName)}；可继续AI生图，也可以直接上传成品图排版。</span><button type="button" data-open-detail-composer>用成品图制作详情页</button>`;
  }
  function applyAnalysis(analysis,{navigate=true,name='竞品详情页模板'}={}){
    const scene=document.querySelector('#scene'),template=document.querySelector('#promptTemplate'),prompt=document.querySelector('#userPrompt');
    if(navigate)document.querySelector('[data-workflow="detail"]')?.click();
    if(scene&&analysis.recommended_scene){const option=[...scene.options].find(item=>item.textContent===analysis.recommended_scene);if(option){scene.value=option.value;scene.dispatchEvent(new Event('change',{bubbles:true}))}}
    if(template&&analysis.recommended_texture){const option=[...template.options].find(item=>item.textContent===analysis.recommended_texture);if(option){template.value=option.value;template.dispatchEvent(new Event('change',{bubbles:true}))}}
    if(prompt){prompt.value=[analysis.creative_prompt,analysis.action&&`动作：${analysis.action}`,analysis.expression&&`表情：${analysis.expression}`].filter(Boolean).join('；').slice(0,500);prompt.dispatchEvent(new Event('input',{bubbles:true}))}
    showApplied(name);document.querySelector('.advanced-settings')?.setAttribute('open','');
    if(navigate){document.querySelector('#studio')?.scrollIntoView({behavior:'smooth'});setTimeout(()=>alert('详情页模板已保存并应用。以后新商品会自动带入这套视觉规则。'),50)}
  }
  button.onclick=async()=>{
    if(!selected.length)return alert('请先选择至少一张竞品参考图');
    button.disabled=true;
    try{
      const estimateResponse=await fetch(`/api/reference/estimate?count=${selected.length}`);const estimate=await estimateResponse.json();
      if(!estimateResponse.ok||!estimate.available)throw Error(estimate.error||estimate.reason||'视觉分析暂不可用');
      if(estimate.balance<estimate.estimated_credits)throw Error(`积分不足：当前 ${estimate.balance}，本次需要 ${estimate.estimated_credits} 积分`);
      if(!confirm(`本次将分析 ${selected.length} 张图片，最多扣 ${estimate.estimated_credits} 积分。调用失败自动退回，是否继续？`))return;
      button.textContent='图片压缩与分析中…';result.innerHTML='<div class="reference-analyzing"><b>火山视觉模型正在综合分析</b><span>积分已预留；失败会自动退回，请勿重复点击</span></div>';
      // Combine all references into one contact sheet. The provider receives a
      // single low-detail image, which prevents multi-image quota surprises.
      const images=[await contactSheet(selected)];
      const response=await fetch('/api/reference/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({analysis_type:type.value,images})});const payload=await response.json();if(!response.ok)throw Error(payload.error||'分析失败');
      const a=payload.analysis||{};result.innerHTML=`<div class="reference-report"><div class="reference-report-head"><div><b>AI视觉策略报告</b><small>${escape(payload.model)} · 已扣 ${payload.credits_charged} 积分 · 余额 ${payload.balance} · 已保存为默认详情页模板</small></div><button type="button" data-apply-reference>一键应用到 AI 生成</button></div><p>${escape(a.summary||'分析完成')}</p><div class="ref-grid"><div><small>场景</small>${escape(a.scene)}</div><div><small>构图</small>${escape(a.composition)}</div><div><small>光线与色调</small>${escape([a.lighting,a.color_tone].filter(Boolean).join(' / '))}</div><div><small>质感</small>${escape(a.texture)}</div><div><small>动作</small>${escape(a.action)}</div><div><small>表情</small>${escape(a.expression)}</div></div><div class="screen-plan"><b>原创转化建议：</b>${escape(a.creative_prompt)}</div></div>`;
      result.querySelector('[data-apply-reference]').onclick=()=>applyAnalysis(a);
    }catch(error){const activation=/未开通|无权限|access/i.test(error.message)?'<a href="https://console.volcengine.com/ark/region:cn-beijing/openManagement?advancedActiveKey=model" target="_blank" rel="noopener">前往火山方舟开通视觉模型</a>':'';result.innerHTML=`<div class="reference-error"><b>未完成分析</b><span>${escape(error.message)}</span>${activation}<small>未发起调用时不扣积分；调用失败时服务端自动退款。</small></div>`}
    finally{button.disabled=false;button.textContent='分析视觉策略'}
  };
  fetch('/api/reference/templates/default').then(response=>response.ok?response.json():null).then(payload=>{if(payload?.template){window.sudiDefaultReferenceTemplate=payload.template;applyAnalysis(payload.template.analysis,{navigate:false,name:payload.template.name})}}).catch(()=>{});
})();
