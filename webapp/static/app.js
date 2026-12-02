"use strict";
const $ = selector => document.querySelector(selector);
const state = {role:"guest", csrf:$("meta[name=csrf-token]").content, section:"products", page:1, total:0, rows:[]};
const sections = {
 dashboard:{title:"运营概览",description:"从 SQL Server 读取订单、销售与库存汇总，每15秒自动更新。",icon:"◉",roles:["staff","admin"]},
 sales:{title:"销售统计",description:"按支付日期统计套餐件数与成交额（含后续退款订单）。",icon:"▧",roles:["staff","admin"],columns:["product_id","name","sales_quantity","sales_amount","order_count"]},
 adjustments:{title:"库存校正记录",description:"查看管理员校正原因、操作键与额度前后值。",icon:"±",roles:["admin"],columns:["adjustment_id","product_id","account_id","operator_id","change_amount","before_current_quota","after_current_quota","before_total_quota","after_total_quota","reason","operation_key","created_at"],action:{admin:"校正库存"}},
 employees:{title:"员工管理",description:"仅管理员可新增、维护及停用店员。历史业务记录保留，不允许物理删除。",icon:"♙",roles:["admin"],columns:["employee_id","name","account","role","status","hire_date"],action:{admin:"新增店员"}},
 products:{title:"商品目录",description:"选择适合你的模型套餐，购买后按实际调用消耗 Token。",icon:"▦",roles:["guest","customer","staff","admin"],columns:["name","model_provider","token_amount","price","status"],action:{admin:"新增商品",customer:"创建订单"}},
 orders:{title:"订单管理",description:"查看订单与成交快照，待支付订单可以继续编辑。",icon:"▤",roles:["customer","staff","admin"],columns:["order_id","user_id","total_amount","total_tokens","status","created_at"],action:{customer:"创建订单"}},
 balances:{title:"Token 余额",description:"各模型供应商独立分账，余额由支付、调用与退款同步维护。",icon:"◫",roles:["customer","staff","admin"],columns:["user_id","model_provider","remaining_tokens","updated_at"]},
 usage:{title:"调用记录",description:"模拟一次 API 调用，核对余额、上游额度与消费流水。",icon:"↗",roles:["customer","staff","admin"],columns:["log_id","user_id","product_id","tokens_used","used_at"],action:{customer:"模拟调用"}},
 inventory:{title:"上游库存",description:"查看当前可用额度与账号状态，通过补货任务增加库存。",icon:"▥",roles:["staff","admin"],columns:["account_id","account_name","provider","current_quota","status","expires_at"],action:{admin:"新增上游账号",staff:"创建补货任务"}},
 restocks:{title:"补货任务",description:"补货完成时同步更新账号配额、库存与变动流水。",icon:"⇄",roles:["staff","admin"],columns:["task_id","account_name","target_amount","actual_amount","status","created_at"],action:{staff:"创建补货任务",admin:"创建补货任务"}},
 refunds:{title:"退款账本",description:"仅退还订单未消费部分；结算凭证为本地模拟，不代表资金到账。",icon:"↶",roles:["customer","staff","admin"],columns:["order_id","refund_amount","refundable_tokens","consumed_tokens","payout_state","requested_at"]}
};
const labels={operator_id:"操作员工编号",adjustment_id:"校正编号",change_amount:"调整 Token",before_current_quota:"调整前可用",after_current_quota:"调整后可用",before_total_quota:"调整前总额度",after_total_quota:"调整后总额度",reason:"校正原因",operation_key:"操作键",sales_quantity:"套餐件数",sales_amount:"成交额",order_count:"订单数",recommended_quantity:"建议补货 Token",minimum_quota:"最低额度（留空使用账号安全阈值）",target_quota:"目标额度",original_subtotal:"原价小计",discount_rate:"折扣率",discount_amount:"优惠金额",subtotal:"应付小计",pricing_rule_version:"定价规则",employee_id:"员工编号",account:"登录账号",role:"所属角色",hire_date:"入职日期",name:"套餐名称",model_provider:"模型供应商",token_amount:"套餐 Token",price:"单价",status:"状态",order_id:"订单编号",user_id:"顾客编号",total_amount:"成交金额",total_tokens:"Token 总量",created_at:"创建时间",remaining_tokens:"可用余额",updated_at:"更新时间",log_id:"调用编号",product_id:"商品编号",tokens_used:"消费 Token",used_at:"调用时间",account_id:"账号编号",account_name:"账号名称",provider:"模型供应商",current_quota:"可用额度",expires_at:"到期时间",task_id:"任务编号",target_amount:"计划补货",actual_amount:"实际补货",refund_amount:"应退金额",refundable_tokens:"回收 Token",consumed_tokens:"已消费 Token",payout_state:"结算状态",requested_at:"申请时间",quantity:"数量",description:"商品描述",required_upstream_tokens:"每套餐上游消耗",total_quota:"初始总额度",safety_threshold:"安全阈值",planned_amount:"计划补货数量",external_payout_ref:"模拟结算编号"};
const statuses={active:"在售 / 有效",inactive_staff:"已停用",inactive:"已下架",discontinued:"已停售",pending:"待处理",paid:"已支付",cancelled:"已取消",refunded:"已退款",partially_refunded:"部分退款",in_progress:"进行中",completed:"已完成",awaiting_transfer:"待模拟结算",settled:"模拟结算完成",suspended:"已暂停",depleted:"额度用尽",expired:"已到期"};
const roles={guest:"游客",customer:"顾客",staff:"店员",admin:"管理员"};
function el(tag,text,className){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(className)n.className=className;return n;}
function button(text,action,kind="subtle"){const n=el("button",text,"button "+kind);n.type="button";n.addEventListener("click",()=>guard(async()=>{n.disabled=true;try{await action();}finally{n.disabled=false;}}));return n;}
async function api(path,method="GET",payload){const options={method,headers:{"Content-Type":"application/json","X-CSRF-Token":state.csrf}};if(method!=="GET")options.body=JSON.stringify(payload||{});let response;try{response=await fetch("/api/v1"+path,options);}catch{throw new Error("服务暂时无法连接，请检查服务状态");}const body=await response.json();if(!response.ok)throw new Error(`${body.message} · 请求 ${body.request_id}`);return body.data;}
async function guard(action){try{await action();}catch(error){const target=($("#editor").open?$(".form-message"):null)||$("#feedback");if(target){target.textContent=error instanceof TypeError?"页面操作失败，请刷新后重试":error.message;target.classList.add("error");}}}
function feedback(text){$("#feedback").className="";$("#feedback").textContent=text;}
function format(value,key){if(value===null||value===undefined)return "—";if(["price","total_amount","refund_amount","sales_amount","original_subtotal","discount_amount","subtotal"].includes(key))return "¥ "+String(value);if(/(_at)$/.test(key))return String(value).replace("T"," ").slice(0,19);if(typeof value==="number"||/^-?\d+$/.test(String(value)))return BigInt(String(value)).toLocaleString("zh-CN");return String(value);}
function renderNavigation(){const nav=$("#navigation");nav.replaceChildren();for(const [key,section]of Object.entries(sections)){if(!section.roles.includes(state.role))continue;const n=button("",()=>switchSection(key));n.className=key===state.section?"active":"";n.append(el("span",section.icon,"nav-icon"),el("span",section.title));nav.append(n);}$("#identity").textContent=roles[state.role]+(state.role!=="guest"?" · 已登录":"");$("#auth-button").textContent=state.role==="guest"?"登录账户":"退出登录";}
async function switchSection(key){state.section=key;state.page=1;$("#search").value="";await load();}
let loadSequence=0;
async function load(){
 const sequence=++loadSequence, sectionName=state.section, section=sections[sectionName];
 renderNavigation();
 $("#breadcrumb").textContent=section.title;
 $("#page-title").textContent=section.title;
 $("#page-description").textContent=section.description;
 const action=section.action?.[state.role];
 $("#primary-action").hidden=!action;
 $("#primary-action").textContent=action||"";
 const dashboard=sectionName==="dashboard";
 $("#dashboard-panel").hidden=!dashboard;
 $("#data-panel").hidden=dashboard;
 $("#workflow-notice").hidden=dashboard;
 renderWeek10Controls();
 if(dashboard){await refreshDashboard();return;}
 $("#search").placeholder=sectionName==="products"?"搜索商品名称或描述":"订单可按编号搜索";
 $("#search-form").hidden= !["products","orders"].includes(sectionName);
 $("#table-body").replaceChildren();
 feedback("正在读取数据…");
 const params=new URLSearchParams({page:state.page,q:$("#search").value});
 let result;
 if(sectionName==="sales")result=await api(`/reports/sales?${new URLSearchParams(salesDates)}`);
 else if(sectionName==="adjustments")result=await api(`/inventory/adjustments?page=${state.page}`);
 else result=await api(`/${sectionName}?${params}`);
 if(sequence!==loadSequence||sectionName!==state.section)return;
 if(sectionName==="sales")renderSalesSummary(result.summary);
 state.rows=result.items||[];state.total=result.total??state.rows.length;
 renderTable();feedback("");
}
function renderTable(){const columns=sections[state.section].columns;const head=el("tr");columns.forEach(key=>head.append(el("th",state.section==="employees"&&key==="name"?"员工姓名":labels[key]||key)));head.append(el("th","操作"));$("#table-head").replaceChildren(head);const body=$("#table-body");body.replaceChildren();for(const row of state.rows){const tr=el("tr");for(const key of columns){const td=el("td");if(["status","payout_state"].includes(key)){const text=state.section==="employees"&&key==="status"?(row[key]==="active"?"在职":"已停用"):(statuses[row[key]]||row[key]||"—");td.append(el("span",text,"badge "+row[key]));}else if(key==="name"){if(state.section==="employees"){td.textContent=row.name||"—";}else{td.append(el("div",row.name,"product-name"),el("div",row.description||`套餐 #${row.product_id}`,"secondary"));}}else{td.textContent=state.section==="employees"&&key==="role"?"店员":format(row[key],key);if(/token|quota|amount|price|_id/.test(key))td.className="mono";}tr.append(td);}const actions=el("td"),wrap=el("div",undefined,"row-actions");rowActions(row,wrap);if(!wrap.children.length)wrap.append(el("span","—"));actions.append(wrap);tr.append(actions);body.append(tr);}$("#record-count").textContent=`共 ${state.total} 条记录`;$("#empty-state").hidden=state.rows.length>0;$("#page-indicator").textContent=`第 ${state.page} / ${Math.max(1,Math.ceil(state.total/20))} 页`;$("#previous").disabled=state.page===1;$("#next").disabled=state.page*20>=state.total;}
function rowActions(row,wrap){const s=state.section,r=state.role;const add=(text,action,kind)=>wrap.append(button(text,action,kind));if(s==="employees"&&r==="admin"){
  add("修改姓名",()=>editStaff(row));
  add("重置密码",()=>staffPassword(row));
  add(row.status==="active"?"停用":"重新启用",()=>staffStatus(row),row.status==="active"?"danger":"subtle");
}if(s==="products"){if(r==="customer")add("选购",()=>orderForm(row));if(r==="guest")add("登录购买",loginForm);if(r==="admin"){add("编辑",()=>productForm(row));add("删除",()=>confirmAction("删除未引用商品？",`/products/${row.product_id}`,"DELETE"),"danger");}}if(s==="orders"){add("详情",()=>orderDetail(row.order_id));if(row.status==="pending"){add("取消",()=>confirmAction("取消此待支付订单？",`/orders/${row.order_id}/cancel`));if(r==="customer")add("模拟支付",()=>confirmAction("模拟支付并发放 Token？",`/orders/${row.order_id}/pay`),"primary");}if(row.status==="paid"&&r==="customer")add("申请退款",()=>confirmAction("回收此订单全部未消费 Token 并登记应退金额？",`/orders/${row.order_id}/refund`));if(r==="admin"&&["pending","cancelled"].includes(row.status))add("删除空单",()=>confirmAction("仅空草稿可删除，继续？",`/orders/${row.order_id}`,"DELETE"),"danger");}if(s==="inventory"){add("补货建议",()=>recommendationForm(row.account_id));add("补货",()=>restockForm(row.account_id));if(r==="admin")add("校正库存",()=>adjustmentForm(row.account_id));if(r==="admin"){add("编辑",()=>accountForm(row));add("删除",()=>confirmAction("仅无业务引用的账号可删除，继续？",`/accounts/${row.account_id}`,"DELETE"),"danger");}}if(s==="restocks"&&["pending","in_progress"].includes(row.status))add("完成补货",()=>simpleForm("完成补货",[{key:"actual_amount",type:"number",value:row.target_amount||"10000"}],data=>api(`/restocks/${row.task_id}/complete`,"POST",data)));if(s==="refunds"&&r==="admin"&&row.payout_state==="awaiting_transfer")add("模拟结算",()=>simpleForm("登记模拟结算凭证",[{key:"external_payout_ref",value:`SIM-${row.order_id}-${Date.now()}`}],data=>api(`/orders/${row.order_id}/settle`,"POST",data),"仅登记本地模拟凭证，不发起外部资金转账。"));}
function createStaff(){
 openEditor("新增店员");const form=el("form");
 form.append(el("p","只创建普通店员（staff）；不能通过此页面创建管理员。密码至少12字节。","help"));
 const grid=el("div",undefined,"form-grid");
 ["name","account","password","password_confirm"].forEach(key=>grid.append(field({key,label:({name:"姓名",account:"登录账号（3–50位字母/数字/下划线）",password:"初始密码",password_confirm:"确认密码"})[key],type:key.includes("password")?"password":"text"})));
 form.append(grid);const submit=appendSubmit(form,"创建店员");
 form.addEventListener("submit",event=>{event.preventDefault();guard(async()=>{submit.disabled=true;try{const data=Object.fromEntries(new FormData(form));await api("/employees","POST",data);$("#editor").close();await load();feedback("店员创建成功");}finally{submit.disabled=false;}});});$("#editor-content").append(form);
}
function editStaff(row){simpleForm("修改店员姓名",[{key:"name",label:"姓名",value:row.name}],data=>api(`/employees/${row.employee_id}`,"PUT",data));}
function staffPassword(row){simpleForm("重置店员密码",[{key:"password",label:"新密码（至少12字节）",type:"password"},{key:"password_confirm",label:"确认新密码",type:"password"}],data=>api(`/employees/${row.employee_id}/password`,"POST",data),"重置后立即撤销该店员的旧登录会话。");}
function staffStatus(row){const next=row.status==="active"?"inactive":"active";simpleForm(next==="inactive"?"停用店员":"重新启用店员",[],()=>api(`/employees/${row.employee_id}/status`,"POST",{status:next}),next==="inactive"?"停用后旧会话立即失效，保留补货和库存操作记录。":"重新启用后，店员可使用现有密码登录。");}
function openEditor(title){$("#editor-title").textContent=title;$("#editor-content").replaceChildren();if(!$("#editor").open)$("#editor").showModal();}
function field(spec){const label=el("label",undefined,"field");label.append(el("span",spec.label||labels[spec.key]||spec.key));let input;if(spec.options){input=el("select");for(const [value,text]of spec.options)input.append(new Option(text,value));}else input=el(spec.type==="textarea"?"textarea":"input");input.name=spec.key;input.setAttribute("aria-label",spec.label||labels[spec.key]||spec.key);if(input.tagName==="INPUT")input.type=spec.type||"text";input.required=spec.required!==false;if(spec.type==="number"){input.min=spec.min??"1";input.step=spec.step||"1";}if(spec.max)input.max=spec.max;input.value=spec.value??"";if(spec.type==="password")input.autocomplete="current-password";label.append(input);return label;}
function appendSubmit(form,text){form.append(el("p","","form-message"));const actions=el("div",undefined,"form-actions");actions.append(button("取消",()=>$("#editor").close()));const submit=el("button",text,"button primary");submit.type="submit";actions.append(submit);form.append(actions);return submit;}
function simpleForm(title,fields,submit,help=""){openEditor(title);const form=el("form");if(help)form.append(el("p",help,"help"));const grid=el("div",undefined,"form-grid");fields.forEach(spec=>grid.append(field(spec)));form.append(grid);const button=appendSubmit(form,"确认提交");form.addEventListener("submit",event=>{event.preventDefault();guard(async()=>{button.disabled=true;try{await submit(Object.fromEntries(new FormData(form)));$("#editor").close();await load();feedback("操作成功，数据已更新");}finally{button.disabled=false;}});});$("#editor-content").append(form);}
function loginForm(){openEditor("登录 TokenHub");const form=el("form");form.append(el("p","顾客使用购买账户，店员和管理员使用员工账户。","help"));form.append(field({key:"kind",label:"登录入口",options:[["customer","顾客登录"],["employee","员工登录"]]}),field({key:"account",label:"账号"}),field({key:"password",label:"密码",type:"password"}));const submit=appendSubmit(form,"登录");const register=button("还没有账号？注册顾客账户",registerForm);register.classList.add("register-link");form.append(register);form.addEventListener("submit",event=>{event.preventDefault();guard(async()=>{submit.disabled=true;try{const result=await api("/auth/login","POST",Object.fromEntries(new FormData(form)));state.role=result.role;state.csrf=result.csrf;$("#editor").close();await switchSection(["staff","admin"].includes(state.role)?"dashboard":"products");feedback("登录成功");}finally{submit.disabled=false;}});});$("#editor-content").append(form);}
function registerForm(){openEditor("注册顾客账户");const form=el("form");form.append(el("p","仅开放普通顾客注册，不提供员工或管理员自助注册。密码至少12字节；这是本地演示环境，不发送验证邮件。","help"));form.append(field({key:"account",label:"账号（3-50位英文字母、数字或下划线）"}),field({key:"email",label:"邮箱",type:"email"}),field({key:"password",label:"密码（至少12字节）",type:"password"}),field({key:"password_confirm",label:"确认密码",type:"password"}));const submit=appendSubmit(form,"创建顾客账号");form.append(button("已有账号？返回登录",loginForm));form.addEventListener("submit",event=>{event.preventDefault();guard(async()=>{submit.disabled=true;try{const data=Object.fromEntries(new FormData(form));const result=await api("/auth/register","POST",data);state.role=result.role;state.csrf=result.csrf;$("#editor").close();await switchSection("products");feedback("注册成功，已自动登录");}finally{submit.disabled=false;}});});$("#editor-content").append(form);}
const providerOptions=["OpenAI","Claude","Gemini","Other"].map(x=>[x,x]);
function productForm(row={}){simpleForm(row.product_id?"编辑商品":"新增商品",[{key:"name",value:row.name},{key:"model_provider",options:providerOptions,value:row.model_provider||"OpenAI"},{key:"price",type:"number",min:"0.01",step:"0.01",value:row.price||"6.90"},{key:"token_amount",type:"number",value:row.token_amount||"100000"},{key:"required_upstream_tokens",type:"number",value:row.required_upstream_tokens||"100000"},{key:"status",options:[["active","在售"],["inactive","下架"],["discontinued","停售"]],value:row.status||"active"},{key:"description",type:"textarea",value:row.description,required:false}],data=>api(row.product_id?`/products/${row.product_id}`:"/products",row.product_id?"PUT":"POST",data));}
function accountForm(row={}){const fields=[{key:"account_name",value:row.account_name},{key:"provider",options:providerOptions,value:row.provider||"OpenAI"},{key:"safety_threshold",type:"number",min:"0",value:row.safety_threshold||"10000"},{key:"status",options:["active","suspended","depleted","expired"].map(x=>[x,statuses[x]]),value:row.status||"active"},{key:"expires_at",type:"datetime-local",value:row.expires_at?.slice(0,16)||"",required:false}];if(!row.account_id)fields.push({key:"total_quota",type:"number",value:"1000000"});simpleForm(row.account_id?"编辑上游账号":"新增上游账号",fields,data=>api(row.account_id?`/accounts/${row.account_id}`:"/accounts",row.account_id?"PUT":"POST",{...data,expires_at:data.expires_at||null}));}
function restockForm(accountId){simpleForm("创建补货任务",[{key:"account_id",type:"number",value:accountId},{key:"planned_amount",type:"number",value:"10000"}],data=>api("/restocks","POST",data));}
async function availableProducts(){const items=[];let page=1,total=1;while(items.length<total){const result=await api(`/products?page=${page}`);items.push(...result.items);total=result.total;if(!result.items.length)break;page++;}return {items:items.filter(item=>item.status==="active")};}
async function usageForm(){const result=await availableProducts();simpleForm("模拟 Token 调用",[{key:"product_id",options:result.items.map(x=>[x.product_id,`${x.name} · #${x.product_id}`])},{key:"tokens_used",type:"number",value:"1000"}],data=>api("/usage","POST",data),"由服务端选择有效的上游账号并计算消耗量，同步扣减余额和上游库存。");}
async function orderForm(selected){
 const {items:products}=await availableProducts();
 const cart=[];
 openEditor("创建订单");
 const form=el("form");
 const picker=field({key:"product_id",label:"选择套餐",options:products.map(product=>[
  product.product_id,`${product.name} · ¥${product.price}`
 ]),value:selected?.product_id});
 const quantity=field({key:"quantity",type:"number",value:"1"});
 const grid=el("div",undefined,"form-grid");
 grid.append(picker,quantity);
 const lines=el("div");
 function selectedItem(){
  const id=picker.querySelector("select").value;
  const qty=quantity.querySelector("input").value;
  if(!/^[1-9]\d*$/.test(qty)||BigInt(qty)>2147483647n)throw new Error("数量须为正整数且不超出范围");
  const product=products.find(item=>String(item.product_id)===id);
  if(!product)throw new Error("请先选择商品");
  return {product_id:product.product_id,quantity:qty,name:product.name};
 }
 function render(){
  lines.replaceChildren();
  for(const [index,item] of cart.entries()){
   const line=el("div",undefined,"order-line");
   line.append(el("span",`${item.name} × ${item.quantity}`,"line-name"),button("移除",()=>{
    cart.splice(index,1);
    render();
   }));
   lines.append(line);
  }
 }
 form.append(grid,button("加入订单明细",()=>{
  cart.push(selectedItem());
  render();
 }),lines);
 const submit=appendSubmit(form,"提交订单");
 form.addEventListener("submit",event=>{
  event.preventDefault();
  guard(async()=>{
   submit.disabled=true;
   try{
    const items=(cart.length?cart:[selectedItem()]).map(({product_id,quantity})=>({product_id,quantity}));
    const data=await api("/orders","POST",{items});
    $("#editor").close();
    await switchSection("orders");
    feedback(`订单 #${data.order_id} 已创建`);
   }finally{submit.disabled=false;}
  });
 });
 $("#editor-content").append(form);
}
async function orderDetail(orderId){const result=await api(`/orders/${orderId}`);openEditor(`订单 #${orderId}`);const content=$("#editor-content"),summary=el("div",undefined,"detail-summary");for(const key of ["status","total_amount","total_tokens"]){const item=el("div",labels[key]);item.append(el("strong",statuses[result.order[key]]||format(result.order[key],key)));summary.append(item);}content.append(summary);for(const item of result.items){const line=el("div",undefined,"order-line");line.append(el("span",`${item.name||"套餐 #"+item.product_id} · ¥${item.unit_price}`,"line-name"));const input=el("input");input.type="number";input.min="1";input.value=item.quantity;input.setAttribute("aria-label",`明细 ${item.detail_id} 数量`);line.append(input);const pricing=el("div",undefined,"pricing-snapshot");for(const key of ["original_subtotal","discount_rate","discount_amount","subtotal","pricing_rule_version"]){if(item[key]!==undefined)pricing.append(el("span",`${labels[key]} ${format(item[key],key)}`));}line.append(pricing);if(state.role==="customer"&&result.order.status==="pending"){line.append(button("更新数量",async()=>{await api(`/orders/${orderId}/items/${item.detail_id}`,"PUT",{quantity:input.value});await load();await orderDetail(orderId);}),button("删除明细",async()=>{await api(`/orders/${orderId}/items/${item.detail_id}`,"DELETE",{});await load();await orderDetail(orderId);},"danger"));}else input.disabled=true;content.append(line);}content.append(el("p","","form-message"));if(state.role==="customer"&&result.order.status==="pending"){content.append(button("增加一项商品",async()=>{const products=await availableProducts();simpleForm("增加订单明细",[{key:"product_id",options:products.items.map(x=>[x.product_id,x.name])},{key:"quantity",type:"number",value:"1"}],data=>api(`/orders/${orderId}/items`,"POST",data));}));}content.append(el("p","已支付订单的价格、数量及 Token 快照不能直接修改。","help"));}
async function confirmAction(message,path,method="POST"){simpleForm("确认操作",[],()=>api(path,method,{}),message);}
const localToday = new Date().toLocaleDateString("en-CA", {timeZone:"Asia/Shanghai"});
const salesDates = {start_date:localToday.slice(0,7)+"-01", end_date:localToday};
function renderWeek10Controls(){
 const controls=$("#week10-controls");controls.replaceChildren();
 $("#sales-summary").replaceChildren();
 $(".pagination").hidden=state.section==="sales";
 $("#empty-state h2").textContent=state.section==="sales"?"该日期区间没有成交记录":"还没有相关记录";
 $("#empty-state p").textContent=state.section==="sales"?"请调整日期后重新查询。":"调整搜索条件，或从右上方开始一笔新操作。";
 if(state.section==="sales"){
  const form=el("form",undefined,"week10-toolbar");
  form.append(field({key:"start_date",label:"开始日期",type:"date",value:salesDates.start_date}),field({key:"end_date",label:"结束日期",type:"date",value:salesDates.end_date}));
  const submit=el("button","查询销售","button primary");submit.type="submit";form.append(submit);
  form.addEventListener("submit",event=>{event.preventDefault();guard(async()=>{Object.assign(salesDates,Object.fromEntries(new FormData(form)));submit.disabled=true;try{await load();}finally{submit.disabled=false;}});});controls.append(form);
 }
 if(state.section==="restocks")controls.append(button("计算补货建议",()=>recommendationForm()));
}
function renderSalesSummary(summary={}){
 const container=$("#sales-summary");container.replaceChildren();
 for(const key of ["order_count","sales_quantity","sales_amount"]){const item=el("div",labels[key]);item.append(el("strong",format(summary[key]??"0",key)));container.append(item);}
}
async function allRows(resource){
 const items=[];let page=1,total=1;
 while(items.length<total){const result=await api(`/${resource}?page=${page}`);items.push(...result.items);total=Number(result.total);if(!result.items.length)break;page++;}
 return items;
}
async function inventoryPicker(form,accountId){
 const [products,accounts]=await Promise.all([allRows("products"),allRows("inventory")]);
 if(!products.length||!accounts.length)throw new Error("请先创建商品和上游账号");
 const grid=el("div",undefined,"form-grid");
 const product=field({key:"product_id",label:"商品",options:products.map(row=>[row.product_id,`${row.name} · ${row.model_provider} · #${row.product_id}`])});
 const account=field({key:"account_id",label:"上游账号",options:[],value:accountId});
 function updateAccounts(){const selected=products.find(row=>String(row.product_id)===product.querySelector("select").value);const select=account.querySelector("select");select.replaceChildren();for(const row of accounts.filter(row=>row.provider===selected?.model_provider))select.append(new Option(`${row.account_name} · 可用 ${row.current_quota} · #${row.account_id}`,row.account_id));if(accountId&&[...select.options].some(option=>option.value===String(accountId)))select.value=accountId;}
 if(accountId){const current=accounts.find(row=>String(row.account_id)===String(accountId));const matching=products.find(row=>row.model_provider===current?.provider);if(matching)product.querySelector("select").value=matching.product_id;}
 product.querySelector("select").addEventListener("change",updateAccounts);updateAccounts();grid.append(product,account);form.append(grid);
}
async function recommendationForm(accountId){
 const form=el("form");await inventoryPicker(form,accountId);openEditor("计算补货建议");
 form.append(field({key:"minimum_quota",type:"number",min:"0",required:false}),field({key:"target_quota",type:"number",min:"0",value:"100000"}));
 const output=el("div",undefined,"recommendation-result");output.setAttribute("role","status");form.append(output);const submit=appendSubmit(form,"计算建议量");
 form.addEventListener("submit",event=>{event.preventDefault();guard(async()=>{submit.disabled=true;try{const data=Object.fromEntries(new FormData(form));if(data.minimum_quota==="")delete data.minimum_quota;const result=await api(`/restocks/recommendation?${new URLSearchParams(data)}`);output.replaceChildren(el("p",`建议补货 ${format(result.recommended_quantity,"recommended_quantity")} Token`));if(BigInt(result.recommended_quantity)>0n)output.append(button("按建议创建补货任务",()=>simpleForm("确认创建补货任务",[{key:"account_id",type:"number",value:data.account_id},{key:"planned_amount",type:"number",value:result.recommended_quantity}],payload=>api("/restocks","POST",payload))));}finally{submit.disabled=false;}});});
 form.addEventListener("input",()=>output.replaceChildren());$("#editor-content").append(form);
}
const pendingAdjustmentStorageKey="tokenhub.inventoryAdjustment.pending";
function pendingAdjustment(){
 const stored=sessionStorage.getItem(pendingAdjustmentStorageKey);
 return stored?JSON.parse(stored):null;
}
function clearPendingAdjustment(operationKey){
 if(pendingAdjustment()?.operation_key===operationKey)sessionStorage.removeItem(pendingAdjustmentStorageKey);
}
async function adjustmentForm(accountId){
 if(state.role!=="admin")throw new Error("仅管理员可以校正库存");
 let pending=pendingAdjustment();
 const form=el("form");await inventoryPicker(form,pending?.payload.account_id||accountId);openEditor("校正库存");
 form.append(field({key:"change_amount",label:"调整 Token（正数增加，负数减少）",type:"text"}),field({key:"reason",label:"校正原因（最多255字）",type:"textarea"}));
 form.querySelector("[name=reason]").maxLength=255;
 form.append(el("p","同时调整账号总额度和可用库存，保留已消费额度。","help"));
 const operationKey=pending?.operation_key||crypto.randomUUID();
 const keyLabel=el("p",`操作键 ${operationKey}`,"help operation-key");form.append(keyLabel);
 const output=el("div");output.setAttribute("role","status");form.append(output);
 const submit=appendSubmit(form,pending?"重试原校正请求":"确认校正库存");
 const newOperation=button("新建校正操作",()=>{clearPendingAdjustment(operationKey);return adjustmentForm(accountId);});
 newOperation.hidden=!pending;
 form.append(newOperation);
 function lockRequest(){
  for(const [key,value]of Object.entries(pending.payload)){
   const input=form.elements.namedItem(key);
   if(input){input.value=value;if(key==="product_id")input.dispatchEvent(new Event("change"));}
  }
  for(const input of form.querySelectorAll("input,select,textarea"))input.disabled=true;
  newOperation.hidden=false;
  submit.textContent="重试原校正请求";
 }
 if(pending){lockRequest();output.append(el("p","已恢复待确认的校正请求。重试会核对原操作结果，新建前请先核对库存校正记录。","help"));}
 form.addEventListener("submit",event=>{
  event.preventDefault();guard(async()=>{
   submit.disabled=true;newOperation.disabled=true;
   try{
    if(!pending){
     pending={operation_key:operationKey,payload:Object.fromEntries(new FormData(form))};
     sessionStorage.setItem(pendingAdjustmentStorageKey,JSON.stringify(pending));
     lockRequest();
    }
    const result=await api("/inventory/adjustments","POST",{...pending.payload,operation_key:pending.operation_key});
    clearPendingAdjustment(pending.operation_key);
    output.replaceChildren();
    for(const key of ["adjustment_id","before_current_quota","after_current_quota","before_total_quota","after_total_quota"]){
     if(result[key]!==undefined)output.append(el("p",`${labels[key]} ${format(result[key],key)}`));
    }
    output.append(el("p","库存校正已保存。再次确认会返回已有记录。","help"));
    await load();feedback("库存校正已保存，可在库存校正记录中核对。");
   }finally{submit.disabled=false;newOperation.disabled=false;}
  });
 });
 $("#editor-content").append(form);
}

$("#close-editor").addEventListener("click",()=>$("#editor").close());

$("#auth-button").addEventListener("click",()=>guard(async()=>{if(state.role==="guest")loginForm();else{await api("/auth/logout","POST",{});state.role="guest";const identity=await api("/auth/session");state.csrf=identity.csrf;await switchSection("products");}}));
$("#search-form").addEventListener("submit",event=>{event.preventDefault();state.page=1;guard(load);});
$("#previous").addEventListener("click",()=>guard(async()=>{state.page--;await load();}));
$("#next").addEventListener("click",()=>guard(async()=>{state.page++;await load();}));
$("#primary-action").addEventListener("click",()=>guard(async()=>{if(state.section==="adjustments")return adjustmentForm();if(state.section==="employees")return createStaff();if(state.section==="products")return state.role==="admin"?productForm():orderForm();if(state.section==="orders")return orderForm();if(state.section==="usage")return usageForm();if(state.section==="inventory")return state.role==="admin"?accountForm():restockForm();if(state.section==="restocks")return restockForm();}));
guard(async()=>{const identity=await api("/auth/session");state.role=identity.role;state.csrf=identity.csrf;state.section=["staff","admin"].includes(state.role)?"dashboard":"products";await load();});
