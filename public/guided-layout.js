// V2.3.6 focused workspace: one job per screen, existing APIs untouched.
(()=>{
  const main=document.querySelector('main');
  const header=main?.querySelector(':scope > header');
  const quick=document.querySelector('.quick-panel');
  const workflow=document.querySelector('.workflow');
  const sections=[...document.querySelectorAll('main > section.panel')];
  if(!main||!header||!quick)return;

  const guide=document.createElement('section');
  guide.className='guided-start';
  guide.innerHTML=`
    <div class="guide-progress"><span class="active"><b>1</b>上传商品图</span><span><b>2</b>选择效果</span><span><b>3</b>确认方案</span><span><b>4</b>审核下载</span></div>
    <div class="guide-heading"><div><p class="eyebrow">从这里开始</p><h2>先上传需要制作的商品图片</h2><p>系统会自动识别颜色、面料和版型，并在生成时保护商品细节。</p></div><div class="guide-help"><b>推荐图片</b>商品完整、光线清楚、无遮挡。建议上传正面图、背面图和细节图，第一张作为主参考图。</div></div>
    <div class="guided-upload-slot"></div>`;
  quick.insertAdjacentElement('beforebegin',guide);
  quick.classList.add('guided-effects');
  const quickTitle=quick.querySelector('.section-title h2');if(quickTitle)quickTitle.textContent='选择你想得到的效果';
  const quickHint=quick.querySelector('.section-title span');if(quickHint)quickHint.textContent='不需要选择模型，系统会自动匹配合适的 AI 服务';

  const uploadSlot=guide.querySelector('.guided-upload-slot');
  const uploadCategories=document.querySelector('#products .upload-categories');
  const smartUpload=document.querySelector('#products .smart-upload');
  const smartPreview=document.querySelector('#smartPreview');
  const smartStatus=document.querySelector('#smartStatus');
  [uploadCategories,smartUpload,smartPreview,smartStatus].forEach(element=>{if(element)uploadSlot.appendChild(element);});
  const productSectionTitle=document.querySelector('#products .section-title h2');if(productSectionTitle)productSectionTitle.textContent='商品档案列表';
  const productSectionHint=document.querySelector('#products .section-title .count-tip');if(productSectionHint)productSectionHint.hidden=true;

  const advanced=document.createElement('details');
  advanced.className='advanced-settings';
  advanced.innerHTML='<summary>高级设置（Prompt 与商品保护）</summary><div class="advanced-settings-body"></div>';
  const studio=document.querySelector('#studio');
  const prompt=document.querySelector('.prompt-builder');
  const lock=document.querySelector('.lock-center');
  if(studio&&prompt&&lock){prompt.insertAdjacentElement('beforebegin',advanced);advanced.querySelector('.advanced-settings-body').append(prompt,lock);}

  const pageCopy={
    products:['商品管理','查看商品档案、识别结果和已有素材。'],
    assets:['素材中心','按商品查看和补充平铺图、挂拍图与细节素材。'],
    studio:['AI 生成','选择商品和目标效果，确认后开始生成。'],
    models:['AI 模特库','管理已授权的品牌模特资产。'],
    reference:['竞品分析','学习视觉结构并转化为原创方案。'],
    tasks:['审核中心','检查生成结果，通过后下载使用。'],
    usage:['数据中心','查看生成用量、积分和成本记录。']
  };
  Object.entries(pageCopy).forEach(([id,copy])=>{const section=document.getElementById(id==='assets'?'products':id);if(!section)return;const context=document.createElement('div');context.className='page-context';context.innerHTML=`<h2>${copy[0]}</h2><p>${copy[1]}</p>`;section.insertAdjacentElement('beforebegin',context);context.dataset.pageContext=id;});

  const nav=[...document.querySelectorAll('aside nav a')];
  const productSelect=document.querySelector('#generateProduct');
  const generateButton=document.querySelector('#generateBtn');
  const advice=document.querySelector('#advice');
  const taskFeedback=document.createElement('section');
  taskFeedback.className='generation-feedback';taskFeedback.hidden=true;
  taskFeedback.innerHTML='<span class="generation-spinner" aria-hidden="true"></span><div><b data-feedback-title>正在提交生成任务</b><p data-feedback-detail>请稍候，不要重复点击。</p></div><button type="button" data-open-review hidden>前往审核中心</button>';
  advice?.insertAdjacentElement('beforebegin',taskFeedback);
  const feedbackTitle=taskFeedback.querySelector('[data-feedback-title]');
  const feedbackDetail=taskFeedback.querySelector('[data-feedback-detail]');
  const reviewButton=taskFeedback.querySelector('[data-open-review]');
  let activeTaskPoll=null;
  function setFeedback(state,title,detail){
    taskFeedback.hidden=false;taskFeedback.dataset.state=state;feedbackTitle.textContent=title;feedbackDetail.textContent=detail;
    taskFeedback.querySelector('.generation-spinner').hidden=['success','failed'].includes(state);reviewButton.hidden=state!=='success';
  }
  async function pollTask(taskId){
    clearTimeout(activeTaskPoll);
    try{
      const response=await fetch(`/api/tasks/${taskId}`);const task=await response.json();
      if(!response.ok)throw new Error(task.error||'无法读取任务状态');
      const status=task.generation_status||task.status;
      if(status==='pending')setFeedback('pending','任务已进入队列','系统正在安排 AI 生成，请勿重复提交。');
      else if(status==='running')setFeedback('running','AI 正在生成图片','通常需要 1–3 分钟，可以留在当前页面等待。');
      else if(status==='success'||task.status==='待审核')setFeedback('success','图片生成完成','结果已进入审核中心，请检查商品细节后下载。');
      else if(status==='failed')setFeedback('failed','生成失败',task.error||'请调整设置后重新生成。');
      if(['pending','running'].includes(status))activeTaskPoll=setTimeout(()=>pollTask(taskId),2000);
    }catch(error){setFeedback('failed','状态读取失败',error.message);}
  }
  document.addEventListener('sudi-generation-submitting',()=>setFeedback('submitting','正在提交生成任务','正在检查商品和生成参数，请勿重复点击。'));
  document.addEventListener('sudi-task-created',event=>{const task=event.detail||{};setFeedback('pending','任务提交成功','已进入生成队列，正在等待 AI 处理。');if(task.id)pollTask(task.id);});
  document.addEventListener('sudi-generation-error',event=>setFeedback('failed','任务提交失败',event.detail?.error||'请检查商品和生成设置。'));
  function updateGenerateReadiness(){
    if(!productSelect||!generateButton)return;
    const ready=Boolean(productSelect.value);
    generateButton.disabled=!ready;
    generateButton.classList.toggle('needs-product',!ready);
    if(!ready){
      generateButton.textContent='请先选择商品';
      if(advice)advice.innerHTML='<b>还差一步：</b>请在上方第一个下拉框选择需要生成的商品。';
    }else{
      const task=document.querySelector('#workflowBadge')?.textContent.replace('当前任务：','')||'图片';
      if(generateButton.textContent==='请先选择商品')generateButton.textContent=`开始 ${task}`;
      if(advice)advice.textContent='商品已选择。确认效果和生成数量后，即可开始生成。';
    }
  }
  productSelect?.addEventListener('change',updateGenerateReadiness);
  updateGenerateReadiness();
  const readinessPoll=setInterval(()=>{updateGenerateReadiness();if(productSelect?.value)clearInterval(readinessPoll);},500);
  reviewButton?.addEventListener('click',()=>showPage('tasks','#tasks'));
  function showPage(page,activeHref){
    document.body.dataset.page=page;document.body.className=document.body.className.replace(/\bpage-\S+/g,'').trim()+` page-${page}`;
    header.classList.toggle('app-page-hidden',page!=='home');guide.classList.toggle('app-page-hidden',page!=='home');quick.classList.toggle('app-page-hidden',page!=='home');
    workflow?.classList.add('app-page-hidden');
    const visibleSection=page==='assets'?'products':page;
    sections.forEach(section=>section.classList.toggle('app-page-hidden',section.id!==visibleSection));
    document.querySelectorAll('[data-page-context]').forEach(context=>context.classList.toggle('app-page-hidden',context.dataset.pageContext!==page));
    nav.forEach(link=>link.classList.toggle('active',activeHref?link.getAttribute('href')===activeHref:link.dataset.route===page));
    window.scrollTo({top:0,behavior:'smooth'});
  }
  nav.forEach(link=>{
    const href=link.getAttribute('href');
    const route=href==='#workspace'?'home':href?.slice(1);
    link.dataset.route=route;
    link.addEventListener('click',event=>{event.preventDefault();showPage(route,href);history.replaceState(null,'',href);});
  });
  document.querySelectorAll('[data-workflow]').forEach(button=>button.addEventListener('click',()=>{
    showPage(button.dataset.workflow==='competitor'?'reference':'studio',button.dataset.workflow==='competitor'?'#reference':'#studio');
    if(button.dataset.workflow!=='competitor'&&!productSelect?.value){updateGenerateReadiness();productSelect?.classList.add('attention');setTimeout(()=>productSelect?.classList.remove('attention'),1600);}
  }));
  showPage(location.hash==='#workspace'||!location.hash?'home':location.hash.slice(1),location.hash||'#workspace');
})();

// V2.3.9: clarify the four-step generation flow and expand practical textures.
(()=>{
  const studio=document.querySelector('#studio'),settings=studio?.querySelector('.studio-settings'),scenePicker=document.querySelector('#sceneVisualPicker'),advanced=studio?.querySelector('.advanced-settings'),parameters=studio?.querySelector('.parameter-row');
  if(!studio||!settings)return;
  const title=(number,name,hint)=>{const node=document.createElement('div');node.className='studio-step-title';node.dataset.studioStep=number;node.innerHTML=`<b>${number}</b><span><strong>${name}</strong><small>${hint}</small></span>`;return node};
  settings.insertAdjacentElement('beforebegin',title(1,'选择商品与生成用途','确定商品、图片用途和模特'));
  scenePicker?.insertAdjacentElement('beforebegin',title(2,'选择场景','可使用预设场景，也可上传自己的参考图'));
  advanced?.insertAdjacentElement('beforebegin',title(3,'设置拍摄质感、动作与表情','也可以先做竞品分析后自动带入'));
  parameters?.insertAdjacentElement('beforebegin',title(4,'确认数量与清晰度','确认积分和参数后提交 Seedream'));
  const select=document.querySelector('#promptTemplate');if(!select)return;
  const textures=[
    ['手机自然实拍','真实手机拍摄质感，自然曝光，轻微手持构图，生活化但清晰'],['电商白底棚拍','白底电商棚拍，柔和均匀布光，商品主体清晰'],['淘宝搜索主图','淘宝搜索主图质感，主体突出，干净高点击构图'],['小红书生活感','小红书生活方式摄影，自然松弛，真实分享感'],['城市街拍','城市街头自然光，真实行走抓拍，松弛日常感'],['韩系自然窗光','韩系低饱和，自然窗光，柔和通透'],['轻奢品牌大片','轻奢品牌摄影，克制布光，高级编辑质感'],['高级室内商业摄影','高级室内商业摄影，空间层次清晰，精致布光'],['咖啡厅生活方式','咖啡厅生活方式摄影，暖色自然光，松弛互动'],['面料细节近拍','面料细节近景，纹理清晰，真实材质与工艺'],['镜面自拍','真实镜面自拍，手机视角，轻微生活杂乱感'],['买家秀真实感','真实买家秀，普通室内光线，自然姿态，不过度修饰']
  ];
  select.innerHTML=textures.map(([name,value])=>`<option value="${value}">${name}</option>`).join('');select.dispatchEvent(new Event('change',{bubbles:true}));
  const picker=document.querySelector('#templateVisualPicker');
  if(picker){picker.innerHTML=textures.map(([name],index)=>{const image=index%8,x=(image%4)*33.333,y=Math.floor(image/4)*100;return `<button type="button" class="visual-choice ${index===0?'selected':''}" data-texture-index="${index}"><span style="background-image:url('/scene-preview-contact-sheet-v1.png');background-size:400% 200%;background-position:${x}% ${y}%"><i>${name.slice(0,4)}</i></span><b>${name}</b></button>`}).join('');picker.onclick=event=>{const choice=event.target.closest('[data-texture-index]');if(!choice)return;select.selectedIndex=Number(choice.dataset.textureIndex);select.dispatchEvent(new Event('change',{bubbles:true}));picker.querySelectorAll('.visual-choice').forEach(node=>node.classList.toggle('selected',node===choice))};}

  const purpose=document.querySelector('#purpose'),badge=document.querySelector('#workflowBadge'),generate=document.querySelector('#generateBtn');
  const taskGuide=document.createElement('div');taskGuide.className='workflow-mode-guide';settings.insertAdjacentElement('afterend',taskGuide);
  const detailModeTabs=document.createElement('div');detailModeTabs.className='detail-mode-tabs';detailModeTabs.hidden=true;taskGuide.insertAdjacentElement('afterend',detailModeTabs);detailModeTabs.innerHTML='<button type="button" data-detail-mode="layout" class="active"><b>AI详情页策划</b><small>先分析 · 2积分</small></button><button type="button" data-detail-mode="ai"><b>AI单独补图</b><small>按生成数量扣积分</small></button>';
  const detailComposer=document.createElement('section');detailComposer.className='detail-composer';detailComposer.hidden=true;taskGuide.insertAdjacentElement('afterend',detailComposer);
  detailModeTabs.insertAdjacentElement('afterend',detailComposer);
  detailComposer.innerHTML=`<div class="detail-composer-head"><div><b>AI自动制作淘宝详情页</b><p>识别成品图、提炼可核实卖点、按竞品模板规划顺序，并只补充缺失素材。</p></div><span>分阶段计费</span></div><div class="detail-template-card"><span>当前模板</span><b id="detailTemplateName">极简高级服装详情页模板</b><small>搭配展示 → 商品信息 → 人物上身 → 版型卖点 → 面料与工艺</small></div><div class="detail-composer-actions"><select id="detailProductSelect"><option value="">先选择商品档案</option></select><label class="upload-ref">选择成品图片（最多20张）<input id="detailFinishedFiles" type="file" accept="image/jpeg,image/png,image/webp" multiple></label><button id="buildDetailPage" type="button">AI分析并生成详情页方案（2积分）</button><button id="composeDetailPage" type="button" disabled>生成并保存详情页长图（0积分）</button><button id="downloadDetailPage" type="button" disabled>下载淘宝详情页 JPG</button></div><div class="detail-cost-note">先扣2积分生成策划方案；缺图不会自动生成，必须再次确认张数和积分。</div><div id="detailPlanResult" class="detail-plan-result" hidden></div><div id="detailSavedResult" class="detail-saved-result" hidden></div><div class="detail-layout-hint"><b>成品图</b><span>AI策划后仍可手工修改所属模块和拖动顺序。</span></div><div id="detailFinishedPreview" class="detail-finished-preview"><p>请先上传已经做好的商品图、人物图、参数图和细节图。</p></div><canvas id="detailPageCanvas" hidden></canvas>`;
  const detailFiles=detailComposer.querySelector('#detailFinishedFiles'),detailPreview=detailComposer.querySelector('#detailFinishedPreview'),buildDetail=detailComposer.querySelector('#buildDetailPage'),composeDetail=detailComposer.querySelector('#composeDetailPage'),downloadDetail=detailComposer.querySelector('#downloadDetailPage'),detailCanvas=detailComposer.querySelector('#detailPageCanvas'),detailProduct=detailComposer.querySelector('#detailProductSelect'),sourceProduct=document.querySelector('#generateProduct'),planResult=detailComposer.querySelector('#detailPlanResult'),savedResult=detailComposer.querySelector('#detailSavedResult');let lastSavedDetailUrl='';
  const detailContinuation=document.createElement('section');detailContinuation.className='detail-continuation';detailContinuation.hidden=true;planResult.insertAdjacentElement('afterend',detailContinuation);const importedDetailUrls=new Set();
  detailComposer.querySelector('.detail-cost-note').textContent='策划优先使用 Seed 2.0 Lite，未开通时在调用前自动切换已开通的Mini；关键补图优先5.0 Pro，未配置Pro成本时降级5.0 Lite；排版和导出0积分。';
  composeDetail.textContent='按竞品模板生成图文详情页（0积分）';
  detailComposer.querySelector('.detail-template-card small').textContent='首屏卖点 → 搭配展示 → 人物上身 → 版型剪裁 → 细节解说 → 面料工艺 → 尺码与洗护';
  detailComposer.querySelector('.detail-layout-hint span').textContent='上传后由AI自动识别用途、提炼卖点并排序；一般不需要手动选择。';
  const detailModules=['首屏双模特视觉','商品信息','洗护说明','尺码推荐','设计解析','细节解说','面料解析','模特展示','搭配推荐','其他素材'];let finishedFiles=[],currentDetailPlan=null;const uploadedFinished=new Set();
  const detailEscape=value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const savedDetailLibrary=document.createElement('section');savedDetailLibrary.className='saved-detail-library';document.querySelector('#productList')?.insertAdjacentElement('beforebegin',savedDetailLibrary);
  function renderSavedDetailLibrary(){if(typeof state==='undefined'||!state)return;const pages=[];for(const product of state.products||[]){for(const asset of product.assets||[]){if(asset.kind==='详情页成品')pages.push({product,asset})}}savedDetailLibrary.hidden=!pages.length;savedDetailLibrary.innerHTML=pages.length?`<div class="saved-detail-library-head"><div><b>已生成详情页</b><span>自动保存在对应商品档案中</span></div><small>${pages.length} 个版本</small></div><div class="saved-detail-library-grid">${pages.map(({product,asset})=>`<article><a href="${detailEscape(asset.url)}" target="_blank"><img src="${detailEscape(asset.url)}" alt="${detailEscape(asset.name)}"></a><div><b>${detailEscape(product.name)}</b><span>${detailEscape(asset.name)}</span><a href="${detailEscape(asset.url)}" download="${detailEscape(asset.name)}">下载JPG</a></div></article>`).join('')}</div>`:''}
  setInterval(renderSavedDetailLibrary,1200);
  async function remoteDetailFile(url,name,module){const response=await fetch(url);if(!response.ok)throw Error(`读取补图失败：${name}`);const blob=await response.blob();return {file:new File([blob],name||'详情页补图.png',{type:blob.type||'image/png'}),module:detailModules.includes(module)?module:'其他素材',aiAssigned:true,remoteUrl:url}}
  function fallbackDetailPlan(){const total=finishedFiles.length,indexes=(from,to)=>Array.from({length:Math.max(0,Math.min(total,to)-from+1)},(_,i)=>from+i);return{product_name:detailProduct.selectedOptions[0]?.textContent||'质感女装',summary:'沿用已保存的竞品极简高级结构，以人物上身、版型线条、面料质感和细节信息完成图文详情页。',selling_points:['利落廓形，修饰身材比例','低饱和配色，日常通勤百搭','面料观感细腻，呈现自然垂坠感','多角度上身展示，细节更直观'],modules:[{order:1,type:'搭配展示',title:'一件多搭 · 日常有型',copy:'通过完整造型与多场景搭配，呈现通勤、日常和轻社交穿着效果。',image_indices:indexes(1,2)},{order:2,type:'商品信息',title:'商品信息 · 一目了然',copy:'颜色、款式与参数请以商品档案和原始参数图为准。',image_indices:indexes(3,4)},{order:3,type:'人物上身',title:'自然上身 · 显瘦利落',copy:'正面、侧面与动态角度共同展示服装比例和实际穿着状态。',image_indices:indexes(5,7)},{order:4,type:'版型剪裁',title:'版型剪裁 · 修饰比例',copy:'结合全身和局部画面说明腰线、裤腿或衣身结构，突出线条与包容度。',image_indices:indexes(8,10)},{order:5,type:'细节解说',title:'细节耐看 · 经得起放大',copy:'从缝线、收边、口袋和局部结构展示商品完成度，不虚构图片中不可见的工艺。',image_indices:indexes(11,12)},{order:6,type:'面料与工艺',title:'面料质感 · 细腻有层次',copy:'根据可见纹理说明面料观感、垂坠和表面质感；具体成分以吊牌为准。',image_indices:indexes(13,14)},{order:7,type:'尺码表',title:'尺码参考',copy:'尺码数据以原始尺码表为准，测量方式不同可能存在合理误差。',image_indices:total>=4?[4]:[]},{order:8,type:'洗护说明',title:'洗护建议',copy:'请以商品洗标为准；深浅色分开洗涤，避免长时间浸泡。',image_indices:[]} ]}}
  function autoModuleForAsset(asset,index){const name=String(asset.name||'').toLowerCase();if(/尺码|size|参数/.test(name)||index===3)return'尺码表';if(index===0)return'首屏核心卖点';if(index<3)return'搭配展示';if(index<7)return'人物上身';if(index<10)return'版型剪裁';if(index<12)return'细节解说';return'面料与工艺'}
  function detailTaskModule(task){const text=String(task.style||'');return text.includes('·')?text.split('·').pop().trim():'其他素材'}
  function completedDetailTasks(){if(typeof state==='undefined'||!state||!detailProduct.value)return[];return(state.tasks||[]).filter(task=>task.product_id===detailProduct.value&&task.workflow==='detail'&&(task.generation_status==='success'||task.status==='success'||task.status==='待审核')&&(task.outputs||[]).length)}
  function renderDetailContinuation(){if(typeof state==='undefined'||!state||!detailProduct.value){detailContinuation.hidden=true;return}const tasks=(state.tasks||[]).filter(task=>task.product_id===detailProduct.value&&task.workflow==='detail'),running=tasks.filter(task=>['pending','running'].includes(task.generation_status)||['pending','running'].includes(task.status)),done=completedDetailTasks(),outputs=done.reduce((sum,task)=>sum+(task.outputs||[]).length,0);if(!tasks.length){detailContinuation.hidden=true;return}detailContinuation.hidden=false;detailContinuation.innerHTML=running.length?`<div><b>补图正在生成</b><p>${running.length} 个任务处理中，完成后这里会自动出现继续制作入口。</p><button type="button" disabled>等待补图完成…</button></div>`:`<div><b>✓ 补图已经完成</b><p>检测到 ${outputs} 张可用补图。无需前往其他页面，直接导入并制作最终详情页。</p><button type="button" data-continue-detail>导入 ${outputs} 张补图并生成成品详情页</button></div>`;const button=detailContinuation.querySelector('[data-continue-detail]');if(button)button.onclick=continueDetailAfterGeneration}
  setInterval(renderDetailContinuation,1500);
  async function continueDetailAfterGeneration(){const button=detailContinuation.querySelector('[data-continue-detail]');if(button){button.disabled=true;button.textContent='正在导入补图…'}try{if(typeof refresh==='function')await refresh();if(!finishedFiles.length){const product=(state.products||[]).find(item=>item.id===detailProduct.value),assets=(product?.assets||[]).filter(asset=>asset.kind!=='详情页成品').slice(0,20);for(const [index,asset] of assets.entries()){if(finishedFiles.length>=20)break;finishedFiles.push(await remoteDetailFile(asset.url,asset.name,autoModuleForAsset(asset,index)))}}const tasks=completedDetailTasks();for(const task of tasks){for(const output of task.outputs||[]){if(finishedFiles.length>=20)break;if(importedDetailUrls.has(output.url)||finishedFiles.some(item=>item.remoteUrl===output.url))continue;finishedFiles.push(await remoteDetailFile(output.url,output.name||`${task.id}.png`,detailTaskModule(task)));importedDetailUrls.add(output.url)}}if(!finishedFiles.length)throw Error('没有找到可用于详情页的图片');if(!currentDetailPlan)currentDetailPlan=fallbackDetailPlan();renderFinished();composeDetail.disabled=false;await composeDetail.onclick()}catch(error){alert(error.message)}finally{renderDetailContinuation()}}
  function syncDetailProducts(){if(!sourceProduct)return;const value=detailProduct.value||sourceProduct.value;detailProduct.innerHTML='<option value="">先选择商品档案</option>'+[...sourceProduct.options].filter(option=>option.value).map(option=>`<option value="${detailEscape(option.value)}">${detailEscape(option.textContent)}</option>`).join('');detailProduct.value=value;if(detailProduct.value)sourceProduct.value=detailProduct.value;const template=window.sudiDefaultReferenceTemplate;if(template)detailComposer.querySelector('#detailTemplateName').textContent=template.name;}
  new MutationObserver(syncDetailProducts).observe(sourceProduct,{childList:true});detailProduct.onchange=()=>{sourceProduct.value=detailProduct.value;sourceProduct.dispatchEvent(new Event('change',{bubbles:true}));try{const product=typeof state!=='undefined'?(state.products||[]).find(item=>item.id===detailProduct.value):null,saved=product?.detail_page_plan||JSON.parse(localStorage.getItem(`sudi-detail-plan:${detailProduct.value}`)||'null');if(saved)renderDetailPlan(saved)}catch(_){}};
  function renderFinished(){detailPreview.innerHTML=finishedFiles.length?finishedFiles.map((item,index)=>`<article draggable="true" data-detail-index="${index}"><span class="detail-drag">⋮⋮</span><img src="${URL.createObjectURL(item.file)}"><div><b>${index+1}. ${detailEscape(item.file.name)}</b>${item.aiAssigned?`<span class="detail-ai-tag">AI已归类：${detailEscape(item.module)}</span>`:'<span class="detail-ai-tag pending">等待AI自动识别</span>'}<details class="detail-manual-adjust"><summary>需要时手动调整</summary><select data-detail-module="${index}">${detailModules.map(module=>`<option ${module===item.module?'selected':''}>${module}</option>`).join('')}</select></details><small>AI会自动排序，也可拖动微调</small></div><button type="button" data-remove-detail="${index}">×</button></article>`).join(''):'<p>尚未选择成品图片。</p>';downloadDetail.disabled=true;}
  detailFiles.onchange=()=>{for(const file of detailFiles.files){if(finishedFiles.length>=20)break;if(!file.type.startsWith('image/'))continue;if(!finishedFiles.some(item=>item.file.name===file.name&&item.file.size===file.size))finishedFiles.push({file,module:'其他素材',aiAssigned:false})}syncDetailProducts();renderFinished();detailFiles.value=''};
  detailPreview.onchange=event=>{const select=event.target.closest('[data-detail-module]');if(select)finishedFiles[Number(select.dataset.detailModule)].module=select.value};
  detailPreview.onclick=event=>{const remove=event.target.closest('[data-remove-detail]');if(remove){finishedFiles.splice(Number(remove.dataset.removeDetail),1);renderFinished()}};
  let draggedDetailIndex=-1;detailPreview.ondragstart=event=>{const card=event.target.closest('[data-detail-index]');if(card){draggedDetailIndex=Number(card.dataset.detailIndex);card.classList.add('dragging')}};detailPreview.ondragend=event=>event.target.closest('[data-detail-index]')?.classList.remove('dragging');detailPreview.ondragover=event=>event.preventDefault();detailPreview.ondrop=event=>{event.preventDefault();const card=event.target.closest('[data-detail-index]');if(!card||draggedDetailIndex<0)return;const target=Number(card.dataset.detailIndex),moved=finishedFiles.splice(draggedDetailIndex,1)[0];finishedFiles.splice(target,0,moved);draggedDetailIndex=-1;renderFinished()};
  async function createPlannerSheet(){const bitmaps=[];for(const item of finishedFiles)bitmaps.push(await createImageBitmap(item.file));const columns=finishedFiles.length<=4?2:finishedFiles.length<=9?3:4,cell=400,rows=Math.ceil(bitmaps.length/columns),canvas=document.createElement('canvas');canvas.width=columns*cell;canvas.height=rows*cell;const context=canvas.getContext('2d');context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);bitmaps.forEach((bitmap,index)=>{const scale=Math.min((cell-24)/bitmap.width,(cell-45)/bitmap.height),width=bitmap.width*scale,height=bitmap.height*scale,x=index%columns*cell+(cell-width)/2,y=Math.floor(index/columns)*cell+30+(cell-30-height)/2;context.drawImage(bitmap,x,y,width,height);context.fillStyle='#111';context.font='bold 18px sans-serif';context.fillText(`参考图 ${index+1}`,index%columns*cell+12,22);bitmap.close?.()});const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.78));const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.onerror=reject;reader.readAsDataURL(blob)});return {type:'image/jpeg',data}}
  function renderDetailPlan(plan){
    plan.modules=(plan.modules||[]).sort((a,b)=>(a.order||0)-(b.order||0));currentDetailPlan=plan;if(detailProduct.value){localStorage.setItem(`sudi-detail-plan:${detailProduct.value}`,JSON.stringify(plan));fetch('/api/products/detail-plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({product_id:detailProduct.value,plan})}).catch(()=>{})}
    const assigned=new Set(),orderedFiles=[];
    for(const module of plan.modules){for(const rawNumber of module.image_indices||[]){const number=Number(rawNumber);if(number<1||number>finishedFiles.length||assigned.has(number))continue;const item=finishedFiles[number-1];item.module=detailModules.includes(module.type)?module.type:'其他素材';item.aiAssigned=true;orderedFiles.push(item);assigned.add(number)}}
    finishedFiles.forEach((item,index)=>{if(!assigned.has(index+1)){item.module='其他素材';item.aiAssigned=true;orderedFiles.push(item)}});finishedFiles=orderedFiles;
    const points=(plan.selling_points||[]).map(point=>`<li contenteditable="true">${detailEscape(point)}</li>`).join('');
    const modules=plan.modules.map((module,index)=>`<article data-plan-module="${index}"><div><span>${String(index+1).padStart(2,'0')}</span><b contenteditable="true" data-plan-title>${detailEscape(module.title||module.type)}</b></div><p contenteditable="true" data-plan-copy>${detailEscape(module.copy||'')}</p><small>AI自动选图：${(module.image_indices||[]).join('、')||'暂无合适图片'}</small>${module.needs_generation?`<label><input type="checkbox" data-generate-missing checked> 缺少素材：生成1张（按模型成本计费）</label>`:'<em>现有图片可用，无需补图</em>'}</article>`).join('');
    planResult.hidden=false;planResult.innerHTML=`<div class="detail-plan-head"><div><b>AI已自动完成详情页方案</b><span>${detailEscape(plan.summary||'卖点、图片用途和详情页顺序已经自动规划')}</span></div><strong>只需审核内容，无需逐张选图</strong></div><section><h4>AI提炼的商品卖点（可修改）</h4><ul>${points}</ul></section><div class="detail-plan-modules">${modules}</div><button type="button" data-generate-plan-missing>确认方案并生成勾选的缺失素材</button>`;
    renderFinished();composeDetail.disabled=false;planResult.querySelector('[data-generate-plan-missing]').onclick=generateMissingAssets;
  }
  async function generateMissingAssets(){
    const selected=[...planResult.querySelectorAll('[data-plan-module]')].filter(card=>card.querySelector('[data-generate-missing]:checked'));
    if(!selected.length)return alert('没有勾选缺失素材，可以直接点击“生成并保存详情页长图”');
    const commercialTypes=new Set(['搭配展示','人物上身','首屏核心卖点']),proCount=selected.filter(card=>commercialTypes.has((currentDetailPlan.modules[Number(card.dataset.planModule)]||{}).type)).length;
    if(!confirm(`将生成 ${selected.length} 张缺失素材：${proCount} 张关键图优先使用5.0 Pro，其余使用5.0 Lite。失败自动退款，是否继续？`))return;
    const button=planResult.querySelector('[data-generate-plan-missing]');button.disabled=true;button.textContent='正在提交补图任务…';
    try{
      for(const card of selected){const index=Number(card.dataset.planModule),module=currentDetailPlan.modules[index]||{},mode=commercialTypes.has(module.type)?'commercial':'standard',response=await fetch('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({product_id:detailProduct.value,style:`淘宝详情页 · ${module.type||'补充素材'}`,workflow:'detail',template:module.generation_prompt||'',user_prompt:module.copy||'',ratio:'3:4',quality:'hd',mode,locks:['颜色','面料','版型','长度','细节','口袋','图案'],count:1,provider:'seedream'})}),payload=await response.json();if(!response.ok)throw Error(payload.error||'补图任务提交失败')}
      if(typeof refresh==='function')await refresh();renderDetailContinuation();detailContinuation.scrollIntoView({behavior:'smooth',block:'center'});
    }catch(error){alert(error.message)}finally{button.disabled=false;button.textContent='确认方案并生成勾选的缺失素材'}
  }
  async function createLongDetail(){
    if(!finishedFiles.length)throw Error('没有可用于详情页的图片');
    const width=900,pad=46,gap=18,bitmaps=[];for(const item of finishedFiles)bitmaps.push({item,bitmap:await createImageBitmap(item.file)});
    const plan=currentDetailPlan||fallbackDetailPlan(),points=(plan.selling_points||[]).filter(Boolean).slice(0,8),planModules=(plan.modules||[]).sort((a,b)=>(a.order||0)-(b.order||0));
    const moduleMap=new Map();for(const entry of bitmaps){const type=entry.item.module||'其他素材';if(!moduleMap.has(type))moduleMap.set(type,[]);moduleMap.get(type).push(entry)}
    const blocks=[];for(const module of planModules){const type=module.type||'其他素材';blocks.push({type,title:module.title||type,copy:module.copy||'',entries:moduleMap.get(type)||[]});moduleMap.delete(type)}for(const [type,entries] of moduleMap)blocks.push({type,title:type,copy:'',entries});
    const textLines=(context,text,maxWidth,maxLines=4)=>{const chars=[...String(text||'')],lines=[];let line='';for(const char of chars){const next=line+char;if(context.measureText(next).width>maxWidth&&line){lines.push(line);line=char;if(lines.length>=maxLines)break}else line=next}if(line&&lines.length<maxLines)lines.push(line);if(chars.length&&lines.length===maxLines)lines[maxLines-1]=lines[maxLines-1].replace(/…?$/,'…');return lines};
    const galleryHeight=entries=>entries.length?Math.ceil(entries.length/2)*520+18:0;
    const heroHeight=1120,pointsHeight=points.length?170+Math.ceil(points.length/2)*128:0;
    let height=heroHeight+pointsHeight+80;for(const block of blocks)height+=190+galleryHeight(block.entries);height+=180;if(height>30000)throw Error('图片过多导致详情页超过淘宝长图限制，请减少图片或分为上下两张');
    detailCanvas.width=width;detailCanvas.height=height;const context=detailCanvas.getContext('2d');
    const drawCover=(bitmap,x,y,w,h)=>{const scale=Math.max(w/bitmap.width,h/bitmap.height),sw=w/scale,sh=h/scale,sx=(bitmap.width-sw)/2,sy=(bitmap.height-sh)/2;context.drawImage(bitmap,sx,sy,sw,sh,x,y,w,h)};
    const drawLines=(lines,x,y,lineHeight)=>{for(const line of lines){context.fillText(line,x,y);y+=lineHeight}return y};
    context.fillStyle='#f4f0e9';context.fillRect(0,0,width,height);
    const hero=bitmaps[0].bitmap;drawCover(hero,0,0,width,heroHeight);const gradient=context.createLinearGradient(0,heroHeight*.48,0,heroHeight);gradient.addColorStop(0,'rgba(15,15,15,0)');gradient.addColorStop(1,'rgba(15,15,15,.76)');context.fillStyle=gradient;context.fillRect(0,0,width,heroHeight);
    context.fillStyle='#fff';context.font='500 18px "Microsoft YaHei",sans-serif';context.fillText('SUDI SELECT · WOMENSWEAR',pad,heroHeight-245);context.font='bold 46px "Microsoft YaHei",sans-serif';const heroTitle=plan.product_name||detailProduct.selectedOptions[0]?.textContent||'质感女装';drawLines(textLines(context,heroTitle,width-pad*2,2),pad,heroHeight-182,58);context.font='24px "Microsoft YaHei",sans-serif';context.fillStyle='rgba(255,255,255,.9)';drawLines(textLines(context,plan.summary||points.slice(0,2).join(' · ')||'从版型、面料与细节，呈现日常穿着的高级质感',width-pad*2,3),pad,heroHeight-88,34);
    let y=heroHeight;
    if(points.length){context.fillStyle='#fff';context.fillRect(0,y,width,pointsHeight);context.fillStyle='#171717';context.font='bold 34px "Microsoft YaHei",sans-serif';context.fillText('DESIGN HIGHLIGHTS  核心卖点',pad,y+64);const cardW=(width-pad*2-gap)/2;points.forEach((point,index)=>{const col=index%2,row=Math.floor(index/2),x=pad+col*(cardW+gap),cy=y+96+row*128;context.fillStyle=index%2?'#f5f1ea':'#eef1ed';context.fillRect(x,cy,cardW,106);context.fillStyle='#9a7b53';context.font='bold 18px sans-serif';context.fillText(String(index+1).padStart(2,'0'),x+18,cy+30);context.fillStyle='#242424';context.font='20px "Microsoft YaHei",sans-serif';drawLines(textLines(context,point,cardW-72,2),x+58,cy+34,29)});y+=pointsHeight}
    blocks.forEach((block,index)=>{context.fillStyle=index%2?'#f4f0e9':'#ffffff';const blockHeight=190+galleryHeight(block.entries);context.fillRect(0,y,width,blockHeight);context.fillStyle='#9a7b53';context.font='bold 18px sans-serif';context.fillText(`0${index+1}`.slice(-2),pad,y+52);context.fillStyle='#1e1e1e';context.font='bold 34px "Microsoft YaHei",sans-serif';context.fillText(block.title||block.type,pad+52,y+58);context.font='19px "Microsoft YaHei",sans-serif';context.fillStyle='#5d5a55';drawLines(textLines(context,block.copy||`${block.type}展示，结合图片呈现商品真实质感与穿着效果。`,width-pad*2,3),pad,y+100,30);let gy=y+176;const cardW=(width-pad*2-gap)/2;block.entries.forEach((entry,imageIndex)=>{const col=imageIndex%2,row=Math.floor(imageIndex/2),x=pad+col*(cardW+gap),iy=gy+row*520;context.fillStyle='#fff';context.fillRect(x,iy,cardW,492);drawCover(entry.bitmap,x,iy,cardW,430);context.fillStyle='#fff';context.fillRect(x,iy+430,cardW,62);context.fillStyle='#222';context.font='bold 17px "Microsoft YaHei",sans-serif';context.fillText(block.type,x+16,iy+458);context.fillStyle='#777';context.font='14px "Microsoft YaHei",sans-serif';context.fillText(block.title||'商品细节展示',x+16,iy+480)});y+=blockHeight});
    context.fillStyle='#1e1e1e';context.fillRect(0,y,width,180);context.fillStyle='#fff';context.font='bold 28px "Microsoft YaHei",sans-serif';context.fillText('好版型 · 好面料 · 经得起细看',pad,y+72);context.font='17px "Microsoft YaHei",sans-serif';context.fillStyle='rgba(255,255,255,.75)';context.fillText('商品信息以实物与商家最终标注为准',pad,y+112);
    bitmaps.forEach(entry=>entry.bitmap.close?.());return detailCanvas;
  }
  buildDetail.onclick=async()=>{let productId=detailProduct.value;if(!finishedFiles.length)return alert('请先选择至少一张已经做好的图片');if(!confirm(`本次只进行AI详情页策划，扣除2积分；不会自动生成缺图。没有商品档案时系统会免费自动建档。是否继续？`))return;buildDetail.disabled=true;buildDetail.textContent='AI正在提炼卖点与规划详情页…';try{if(!productId){const createdResponse=await fetch('/api/products',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:`详情页商品 ${new Date().toLocaleDateString()}`,sku:'',color:'',fabric:''})}),created=await createdResponse.json();if(!createdResponse.ok)throw Error(created.error||'自动建立商品档案失败');productId=created.id;const option=document.createElement('option');option.value=created.id;option.textContent=created.name;detailProduct.appendChild(option);detailProduct.value=created.id;sourceProduct.appendChild(option.cloneNode(true));sourceProduct.value=created.id}for(const [itemIndex,item] of finishedFiles.entries()){const key=`${item.file.name}:${item.file.size}`;if(uploadedFinished.has(key))continue;const kind=itemIndex===0?'主商品图':'详情页素材',response=await fetch(`/api/upload?product_id=${encodeURIComponent(productId)}&kind=${encodeURIComponent(kind)}&filename=${encodeURIComponent(item.file.name)}`,{method:'POST',body:item.file}),payload=await response.json();if(!response.ok)throw Error(payload.error||'图片保存失败');uploadedFinished.add(key)}const sheet=await createPlannerSheet(),response=await fetch('/api/reference/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({analysis_type:'AI详情页策划',images:[sheet]})}),payload=await response.json();if(!response.ok)throw Error(payload.error||'详情页策划失败');renderDetailPlan(payload.analysis||{});}catch(error){alert(error.message)}finally{buildDetail.disabled=false;buildDetail.textContent='AI分析并生成详情页方案（2积分）'}};
  composeDetail.onclick=async()=>{const productId=detailProduct.value;if(!productId)return alert('请先选择商品档案');composeDetail.disabled=true;composeDetail.textContent='正在按竞品结构生成图文详情页…';try{await createLongDetail();const blob=await new Promise((resolve,reject)=>detailCanvas.toBlob(value=>value?resolve(value):reject(Error('详情页长图导出失败')),'image/jpeg',.92));const stamp=new Date().toISOString().replace(/[:.]/g,'-'),filename=`淘宝图文详情页-${stamp}.jpg`,response=await fetch(`/api/upload?product_id=${encodeURIComponent(productId)}&kind=${encodeURIComponent('详情页成品')}&filename=${encodeURIComponent(filename)}`,{method:'POST',body:blob}),payload=await response.json();if(!response.ok)throw Error(payload.error||'详情页长图保存失败');lastSavedDetailUrl=payload.url;downloadDetail.disabled=false;savedResult.hidden=false;savedResult.innerHTML=`<div><b>✓ 图文详情页已生成并保存</b><p>已包含核心卖点、模块解说、面料工艺、细节说明与尺码模块。保存位置：素材中心 → 当前商品 → 详情页成品</p><a href="${detailEscape(payload.url)}" target="_blank"><img src="${detailEscape(payload.url)}" alt="已保存的图文详情页"></a><div><a class="saved-detail-download" href="${detailEscape(payload.url)}" download="${detailEscape(filename)}">下载JPG</a><button type="button" data-open-saved-assets>在素材中心查看</button></div></div>`;savedResult.querySelector('[data-open-saved-assets]').onclick=()=>document.querySelector('aside nav a[href="#assets"]')?.click();if(typeof refresh==='function')await refresh()}catch(error){alert(error.message)}finally{composeDetail.disabled=false;composeDetail.textContent='重新按竞品模板生成图文详情页（0积分）'}};
  downloadDetail.onclick=()=>detailCanvas.toBlob(blob=>{const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='苏迪-商品详情页.jpg';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)},'image/jpeg',.92);
  const competitorModuleAliases={'首屏核心卖点':'首屏双模特视觉','搭配展示':'搭配推荐','人物上身':'模特展示','版型剪裁':'设计解析','面料与工艺':'面料解析','尺码表':'尺码推荐'};
  const canonicalDetailModule=value=>competitorModuleAliases[value]||value||'其他素材';
  async function createCompetitorDetailPage(){
    if(!finishedFiles.length)throw Error('没有可用于详情页的图片');
    const W=900,P=54,C=W-P*2,images=[];
    for(const [index,item] of finishedFiles.entries())images.push({index,item,bmp:await createImageBitmap(item.file)});
    const plan=currentDetailPlan||fallbackDetailPlan(),modules=(plan.modules||[]).map(item=>({...item,type:canonicalDetailModule(item.type)}));
    const module=type=>modules.find(item=>item.type===type)||{},groups=new Map();
    images.forEach(entry=>{const key=canonicalDetailModule(entry.item.module);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(entry)});
    const named=re=>images.find(entry=>re.test(String(entry.item.file.name||''))),unique=list=>[...new Map(list.filter(Boolean).map(entry=>[entry.index,entry])).values()];
    const cover=unique([...(groups.get('首屏双模特视觉')||[]),...images]).slice(0,2);
    const size=unique([...(groups.get('尺码推荐')||[]),named(/尺码|size|参数|table/i),images.find(entry=>entry.index===3&&entry.bmp.width>entry.bmp.height)]).slice(0,1);
    const detail=unique([...(groups.get('细节解说')||[]),...(groups.get('设计解析')||[]),...images.slice(2)]).filter(entry=>!cover.includes(entry)&&!size.includes(entry)).slice(0,4);
    const fabric=unique([...(groups.get('面料解析')||[]),named(/面料|fabric|材质|纹理/i),...images.filter(entry=>entry.bmp.width>entry.bmp.height*1.4)]).filter(entry=>!size.includes(entry)).slice(0,1);
    const look=unique([...(groups.get('模特展示')||[]),...images]).filter(entry=>!cover.includes(entry)&&!size.includes(entry)&&!detail.includes(entry)&&!fabric.includes(entry)).slice(0,2);
    const recommend=unique([...(groups.get('搭配推荐')||[]),...images.slice().reverse()]).filter(entry=>!size.includes(entry)&&!fabric.includes(entry)).slice(0,1);
    const h={cover:1020,info:540,care:290,size:size.length?650:290,design:300+detail.length*640,fabric:fabric.length?880:310,look:look.length?300+look.length*730:280,recommend:recommend.length?850:280,foot:145},H=Object.values(h).reduce((a,b)=>a+b,0);
    detailCanvas.width=W;detailCanvas.height=H;const x=detailCanvas.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,W,H);
    const wrap=(value,maxWidth,max=6)=>{const out=[];let line='';for(const char of [...String(value||'')]){if(x.measureText(line+char).width>maxWidth&&line){out.push(line);line=char;if(out.length>=max)break}else line+=char}if(line&&out.length<max)out.push(line);return out};
    const drawText=(value,px,py,maxWidth,lh=32,max=6,align='left')=>{x.textAlign=align;for(const line of wrap(value,maxWidth,max)){x.fillText(line,px,py);py+=lh}x.textAlign='left';return py};
    const contain=(bmp,px,py,w,height)=>{const s=Math.min(w/bmp.width,height/bmp.height),dw=bmp.width*s,dh=bmp.height*s;x.drawImage(bmp,px+(w-dw)/2,py+(height-dh)/2,dw,dh)};
    const crop=(bmp,px,py,w,height)=>{const s=Math.max(w/bmp.width,height/bmp.height),sw=w/s,sh=height/s;x.drawImage(bmp,(bmp.width-sw)/2,(bmp.height-sh)/2,sw,sh,px,py,w,height)};
    const title=(en,cn,py)=>{x.fillStyle='#111';x.textAlign='center';x.font='500 34px Arial';x.fillText(en,W/2,py);x.font='21px "Microsoft YaHei"';x.fillStyle='#555';x.fillText(cn,W/2,py+38);x.textAlign='left'};
    let y=0;x.fillStyle='#fafafa';x.fillRect(0,y,W,h.cover);x.textAlign='center';x.fillStyle='#111';x.font='500 28px Arial';x.fillText('SUDI · NEW COLLECTION',W/2,58);x.font='17px Arial';x.fillStyle='#777';x.fillText('COMMERCIAL LOOKBOOK',W/2,89);x.textAlign='left';const gap=14,cw=(C-gap)/2;
    if(cover[0])crop(cover[0].bmp,P,125,cw,770);if(cover[1])crop(cover[1].bmp,P+cw+gap,125,cw,770);else if(cover[0])crop(cover[0].bmp,P+cw+gap,125,cw,770);
    x.fillStyle='#111';x.textAlign='center';x.font='bold 29px "Microsoft YaHei"';x.fillText(plan.product_name||detailProduct.selectedOptions[0]?.textContent||'商品展示',W/2,954);x.textAlign='left';y+=h.cover;
    title('INFORMATION','产品信息',y+65);const info=module('商品信息'),rows=[['品名',plan.product_name||'以商品档案为准'],['面料',plan.fabric||info.copy||'请补充真实吊牌成分'],['颜色','以实物与商品档案为准'],['版型','根据实拍图展示，不虚构参数']];let ry=y+160;rows.forEach(([label,value])=>{x.strokeStyle='#e9e9e9';x.beginPath();x.moveTo(P,ry-20);x.lineTo(W-P,ry-20);x.stroke();x.fillStyle='#222';x.font='bold 21px "Microsoft YaHei"';x.fillText(label,P,ry+17);x.fillStyle='#666';x.font='19px "Microsoft YaHei"';drawText(value,W-P,ry+17,530,29,2,'right');ry+=82});y+=h.info;
    x.fillStyle='#fafafa';x.fillRect(0,y,W,h.care);title('CARE GUIDE','洗护说明',y+58);['以洗标为准','深浅分洗','避免久泡','低温整烫'].forEach((label,i)=>{const cx=P+C/8+i*C/4;x.strokeStyle='#999';x.lineWidth=2;x.beginPath();x.arc(cx,y+158,29,0,Math.PI*2);x.stroke();x.fillStyle='#777';x.textAlign='center';x.font='17px "Microsoft YaHei"';x.fillText(label,cx,y+212)});x.textAlign='left';y+=h.care;
    title('SIZE GUIDE','尺码推荐',y+58);if(size[0])contain(size[0].bmp,P,y+112,C,h.size-135);else{x.fillStyle='#f6f6f6';x.fillRect(P,y+115,C,110);x.fillStyle='#777';x.font='19px "Microsoft YaHei"';x.textAlign='center';x.fillText('缺少真实尺码表，请补充后再发布',W/2,y+178);x.textAlign='left'}y+=h.size;
    x.fillStyle='#fafafa';x.fillRect(0,y,W,h.design);title('DESIGN IDEA','设计解析与细节卖点',y+58);x.fillStyle='#444';x.font='20px "Microsoft YaHei"';let dy=drawText(module('设计解析').copy||module('细节解说').copy||plan.summary||'结合实拍图说明版型、剪裁和真实可见细节。',P,y+132,C,33,4);x.font='18px "Microsoft YaHei"';for(const point of (plan.selling_points||[]).slice(0,4))dy=drawText(`• ${point}`,P,dy+5,C,29,2);let iy=y+290;detail.forEach((entry,i)=>{contain(entry.bmp,P,iy,C,510);x.fillStyle='#111';x.font='bold 21px "Microsoft YaHei"';x.fillText(`▼ ${['版型轮廓','剪裁结构','工艺细节','局部质感'][i]||'细节展示'}`,P,iy+548);x.fillStyle='#777';x.font='17px "Microsoft YaHei"';x.fillText('仅说明图片中真实可见的结构与工艺，具体信息以实物为准。',P,iy+580);iy+=640});y+=h.design;
    title('FABRIC','面料解析',y+58);if(fabric[0])crop(fabric[0].bmp,0,y+112,W,540);else{x.fillStyle='#f3f3f3';x.fillRect(0,y+112,W,165);x.fillStyle='#777';x.textAlign='center';x.font='19px "Microsoft YaHei"';x.fillText('缺少面料微距图，请上传真实面料近景',W/2,y+200);x.textAlign='left'}x.fillStyle='#555';x.font='19px "Microsoft YaHei"';drawText(module('面料解析').copy||'根据真实面料近景说明纹理、垂坠与触感；成分比例以吊牌为准。',W/2,y+(fabric[0]?715:285),C,31,4,'center');y+=h.fabric;
    x.fillStyle='#fafafa';x.fillRect(0,y,W,h.look);title('LOOKBOOK','模特展示',y+58);let ly=y+110;look.forEach(entry=>{contain(entry.bmp,P,ly,C,650);ly+=730});if(!look.length){x.fillStyle='#777';x.textAlign='center';x.font='19px "Microsoft YaHei"';x.fillText('暂无额外模特展示图',W/2,y+175);x.textAlign='left'}y+=h.look;
    title('RECOMMEND','搭配推荐',y+58);if(recommend[0])contain(recommend[0].bmp,P,y+110,C,680);else{x.fillStyle='#777';x.textAlign='center';x.font='19px "Microsoft YaHei"';x.fillText('暂无搭配推荐图',W/2,y+175);x.textAlign='left'}y+=h.recommend;
    x.fillStyle='#181818';x.fillRect(0,y,W,h.foot);x.fillStyle='#fff';x.textAlign='center';x.font='bold 25px "Microsoft YaHei"';x.fillText('真实信息 · 清晰结构 · 发布前复核',W/2,y+61);x.fillStyle='#bbb';x.font='15px "Microsoft YaHei"';x.fillText('面料成分、尺码和洗护信息必须按实物确认',W/2,y+98);x.textAlign='left';images.forEach(entry=>entry.bmp.close?.());return detailCanvas;
  }
  // The final exporter is intentionally overridden here. The earlier exporter is
  // kept for backward compatibility with saved sessions, while new exports use
  // the competitor-derived, white editorial detail-page structure.
  createLongDetail=async function(){
    return createCompetitorDetailPage();
  };
  const modes={
    tryon:{name:'AI换装',step2:'选择模特与场景',hint:'决定人物、环境和成片氛围',purposes:['淘宝搜索主图','穿搭图','详情页第一屏'],prepare:'商品正面图；模特可随机或从模特库选择',result:'保持服装颜色、版型和细节，生成真人上身效果',accent:'👗'},
    scene:{name:'AI换场景',step2:'选择目标场景',hint:'保留商品主体，只改变拍摄环境',purposes:['场景替换图','淘宝搜索主图','小红书种草图'],prepare:'已有商品图或模特穿着图；选择预设或上传场景参考',result:'人物和服装尽量不变，重建背景、光线和空间关系',accent:'🏙'},
    recolor:{name:'服装改色',step2:'选择目标颜色',hint:'场景不是必填，重点描述准确色值',purposes:['黑色','白色','米色','卡其色','藏青色','自定义颜色（在描述中填写）'],prepare:'清晰商品图；选择目标颜色，特殊色请在描述中填写色号',result:'只调整服装颜色，锁定面料纹理、结构和辅料',accent:'🎨',compact:true},
    model:{name:'模特替换',step2:'选择授权模特',hint:'优先从AI模特库选择固定人物',purposes:['品牌模特展示图','同款多模特对比','淘宝搜索主图'],prepare:'商品图；模特库中的授权全身照',result:'保持商品不变，将服装自然穿着到指定模特身上',accent:'👤'},
    detail:{name:'详情页生成',step2:'选择详情页模块',hint:'按一个明确模块生成，便于审核和排版',purposes:['详情页第一屏','卖点展示模块','面料细节模块','穿搭场景模块','尺寸说明背景'],prepare:'主商品图、细节图；选择本次要制作的详情模块',result:'生成单个可审核素材，不直接把文字烤进图片',accent:'📄',detail:true}
  };
  function applyMode(key){
    const mode=modes[key];if(!mode)return;studio.dataset.workflowMode=key;detailModeTabs.hidden=key!=='detail';if(key==='detail'){studio.dataset.detailMode='layout';detailComposer.hidden=false;syncDetailProducts();detailModeTabs.querySelectorAll('button').forEach(button=>button.classList.toggle('active',button.dataset.detailMode==='layout'))}else{delete studio.dataset.detailMode;detailComposer.hidden=true;}
    if(purpose){purpose.innerHTML=mode.purposes.map(item=>`<option>${item}</option>`).join('');purpose.selectedIndex=0;}
    if(badge)badge.textContent=`当前任务：${mode.name}`;if(generate)generate.textContent=`开始 ${mode.name}`;
    const step2=studio.querySelector('[data-studio-step="2"]');if(step2){step2.querySelector('strong').textContent=mode.step2;step2.querySelector('small').textContent=mode.hint;}
    taskGuide.innerHTML=`<div class="workflow-mode-icon">${mode.accent}</div><div><b>${mode.name}模式</b><p><strong>需要准备：</strong>${mode.prepare}</p><p><strong>生成结果：</strong>${mode.result}</p></div><span>已切换专用流程</span>`;
  }
  document.querySelectorAll('[data-workflow]').forEach(button=>button.addEventListener('click',()=>applyMode(button.dataset.workflow)));
  detailModeTabs.onclick=event=>{const button=event.target.closest('[data-detail-mode]');if(!button)return;studio.dataset.detailMode=button.dataset.detailMode;detailComposer.hidden=button.dataset.detailMode!=='layout';detailModeTabs.querySelectorAll('button').forEach(item=>item.classList.toggle('active',item===button));if(button.dataset.detailMode==='layout')syncDetailProducts()};
  document.addEventListener('click',event=>{if(event.target.closest('[data-open-detail-composer]')){document.querySelector('[data-workflow="detail"]')?.click();detailComposer.scrollIntoView({behavior:'smooth',block:'start'})}});
  applyMode('tryon');
})();
