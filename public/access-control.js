// V2.3.9 navigation and role-based management visibility.
(()=>{
  const adminRoles=new Set(['admin','owner']);
  const access={ready:false,isAdmin:false,user:null};
  window.sudiAccess=access;
  document.title='苏迪 AI 生图助手 · V2.3.9';
  const brandVersion=document.querySelector('aside .brand small');if(brandVersion)brandVersion.textContent='商业版 V2.3.9 · 电商服装 AI 摄影棚';
  const nav=document.querySelector('aside nav');
  const labels={'#workspace':'首页工作台','#products':'商品管理','#studio':'AI生成','#models':'AI模特库','#reference':'竞品分析','#tasks':'审核中心','#usage':'数据中心'};
  nav?.querySelectorAll('a').forEach(link=>{const label=labels[link.getAttribute('href')];if(label)link.textContent=label;});
  const productsLink=nav?.querySelector('a[href="#products"]');
  const studioLink=nav?.querySelector('a[href="#studio"]');
  if(productsLink&&studioLink){
    const assetsLink=document.createElement('a');assetsLink.href='#assets';assetsLink.textContent='素材中心';studioLink.insertAdjacentElement('afterend',assetsLink);
    const anchor=document.createElement('span');anchor.id='assets';anchor.className='nav-anchor';document.querySelector('#products .upload-categories')?.insertAdjacentElement('beforebegin',anchor);
  }
  document.querySelector('.settings-entry')?.remove();
  if(nav){const button=document.createElement('button');button.id='openSettings';button.type='button';button.className='system-settings-entry';button.innerHTML='<span>⚙</span><b>系统设置</b>';nav.appendChild(button);}
  const applyRole=()=>{
    document.body.classList.toggle('role-admin',access.isAdmin);document.body.classList.toggle('role-user',!access.isAdmin);
    document.querySelectorAll('[data-admin-only]').forEach(element=>element.hidden=!access.isAdmin);
    const allowedUserLinks=new Set(['#products','#studio','#assets','#tasks']);
    document.querySelectorAll('aside nav a').forEach(link=>{link.hidden=!access.isAdmin&&!allowedUserLinks.has(link.getAttribute('href'));if(!access.isAdmin&&link.getAttribute('href')==='#tasks')link.textContent='历史记录';});
    const settingsButton=document.querySelector('#openSettings');if(settingsButton)settingsButton.hidden=!access.isAdmin;
    document.dispatchEvent(new CustomEvent('sudi-access-ready',{detail:access}));
  };
  fetch('/api/auth/me').then(response=>response.json()).then(result=>{access.user=result.user||null;access.isAdmin=Boolean(access.user&&adminRoles.has(access.user.role));}).catch(()=>{access.isAdmin=false;}).finally(()=>{access.ready=true;applyRole();});
})();
