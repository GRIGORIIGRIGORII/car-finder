(() => {
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const button = (text, fn) => {
    const b = el("button", text);
    b.type = "button";
    b.onclick = fn;
    return b;
  };
  const token = () => document.querySelector("[name=csrfmiddlewaretoken]")?.value;
  const demo = document.querySelector("[data-cars]");
  if (demo) {
    const cars = [
      ["2023 Toyota Highlander XLE", "$32,900", "38,450 mi", "Dallas, TX", "Dealer", "Day 12"],
      ["2022 Honda Pilot EX-L", "$30,750", "42,180 mi", "Plano, TX", "Private seller", "Day 7"],
      ["2023 Mazda CX-9 Touring", "$31,490", "35,610 mi", "Irving, TX", "Dealer", "Day 3"],
    ];
    cars.forEach(([vehicle,price,mileage,city,seller,day],i)=>{
      const card=el("div");
      Object.assign(card.dataset,{item:String(i),vehicle,price,mileage,city,seller,day});
      card.append(el("time",day+" · Verified by phone"),el("h3",vehicle),
        el("p",[price,mileage,city,seller].join(" · ")),el("p","AWD · Third row confirmed · Sample listing"));
      demo.append(card);
    });
  }
  const garage=document.querySelector(".fc-garage");
  if(garage && garage.querySelector("[data-item]")){
    const cards=[...garage.querySelectorAll("[data-item]")];
    let onlySaved=false;
    const tools=el("div",null,"fc-tools");
    const matrix=el("div",null,"fc-matrix");
    const filter=button("Favorites",()=>{onlySaved=!onlySaved;refresh()});
    const compare=button("Compare",()=>{
      matrix.replaceChildren();
      const pair=cards.filter(c=>c.querySelector("input").checked);
      for(const [field,label] of Object.entries({vehicle:"Vehicle",price:"Asking price",mileage:"Mileage",city:"Location",seller:"Seller",day:"Verified",details:"Notes"})){
        if(!pair.some(c=>c.dataset[field]))continue;
        for(const car of pair){
          const box=el("div");
          box.append(el("strong",label),car.dataset[field]||"Not provided");
          matrix.append(box);
        }
      }
      matrix.scrollIntoView({block:"center"});
    });
    const info=el("p");
    info.setAttribute("role","status");
    tools.append(filter,compare);
    garage.querySelector("h2").after(tools,info,matrix);
    function refresh(){
      matrix.replaceChildren();
      const total=cards.filter(c=>c.dataset.saved==="yes").length;
      filter.textContent=onlySaved?"Show all":"Favorites ("+total+")";
      filter.setAttribute("aria-pressed",onlySaved);
      for(const card of cards){
        card.hidden=onlySaved && card.dataset.saved!=="yes";
        if(card.hidden)card.querySelector("input").checked=false;
      }
      const boxes=cards.map(c=>c.querySelector("input"));
      const n=boxes.filter(b=>b.checked).length;
      boxes.forEach(b=>b.disabled=!b.checked && n===2);
      compare.disabled=n!==2;
      compare.textContent="Compare ("+n+"/2)";
      info.textContent=onlySaved&&!total?"Save a car to see it here.":"Select two cars to compare side by side.";
    }
    for(const card of cards){
      const key="findcars.sample."+card.dataset.item;
      if(demo)try{card.dataset.saved=localStorage.getItem(key)||"no"}catch{}
      const paint=()=>{
        const saved=card.dataset.saved==="yes";
        save.textContent=saved?"♥ Saved":"♡ Save";
        save.setAttribute("aria-pressed",saved);
      };
      const save=button("",async()=>{
        const value=card.dataset.saved==="yes"?"no":"yes";
        save.disabled=true;
        try{
          if(demo)localStorage.setItem(key,value);
          else{
            const result=await fetch("/favorite/"+card.dataset.item+"/",{method:"POST",headers:{"X-CSRFToken":token()},body:new URLSearchParams({value})});
            if(!result.ok)throw Error();
          }
          card.dataset.saved=value;
          paint();refresh();
        }catch{info.textContent="Couldn’t save this change. Check your session or browser storage."}
        finally{save.disabled=false}
      });
      paint();
      const label=el("label"), box=el("input");
      box.type="checkbox";box.onchange=refresh;
      label.append(box," Compare");
      const actions=el("div");actions.append(save,label);card.append(actions);
    }
    refresh();
  }

  const chat=el("dialog",null,"fc-chat");
  chat.setAttribute("aria-label","FindCars help");
  const top=el("div","Have questions? We’re here to help.","fc-top");
  const close=button("×",()=>chat.close());
  close.setAttribute("aria-label","Close chat");
  top.append(close);
  const body=el("div",null,"fc-body");
  chat.append(top,body);
  const launch=button("",()=>chat.showModal());
  launch.className="fc-bubble";
  launch.setAttribute("aria-label","Open FindCars chat");
  launch.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 4h18v13H10l-6 4v-4H3Z" stroke-linejoin="round"/><path d="M7 9h10M7 13h6"/></svg><span>Chat</span>';
  document.body.append(launch,chat);
  document.querySelectorAll("[data-help]").forEach(b=>b.onclick=launch.onclick);
  const live=document.body.hasAttribute("data-member");
  const staff=document.body.hasAttribute("data-staff");
  let channel="/chat/",timer,busy=false;
  const log=el("div",null,"fc-log");
  log.setAttribute("role","log");
  const note=el("p");note.setAttribute("role","status");
  if(!staff){
    body.append(el("strong","Instant answers · Automated"));
    const answer=el("p","Choose a question below.");
    answer.setAttribute("aria-live","polite");
    const topics={
      "How much?":"$299 paid once after acceptance. That’s about $9.97 per day over 30 days. No subscription.",
      "How many listings?":"All verified matches for 30 days, even after the third. Results vary by location and requirements.",
      "Refunds":"Fewer than three qualifying listings after the full 30 days? We automatically refund $299.",
      "Can I cancel?":"Cancel before the first qualifying listing for a full refund. Voluntarily stopping later ends the guarantee without a refund, subject to applicable law.",
      "What’s verified?":"We check your mandatory requirements and call the seller about price and availability. Arrange your own vehicle inspection before buying."
    };
    const choices=el("div");
    for(const [q,a] of Object.entries(topics)){
      const option=button(q,()=>answer.textContent=a);
      option.dataset.topic="";choices.append(option);
    }
    body.append(choices,answer);
    const terms=el("a","Full refund and cancellation terms →");
    terms.href=document.body.hasAttribute("data-server")?"/pricing.html#cancellation":"pricing.html#cancellation";
    body.append(terms);
  }
  if(!live && !staff){
    if(document.body.hasAttribute("data-server")){
      const link=el("a","Sign in to message our team →");link.href="/login/";
      body.append(el("hr"),link);
    }else body.append(el("p","Site preview · Staff chat is not connected. Please don’t share personal information."));
  }else{
    const input=el("textarea");input.maxLength=1500;input.rows=2;
    input.placeholder="Write a message…";input.setAttribute("aria-label","Message");
    const send=button("Send",()=>update(input.value.trim()));
    const threads=el("div");
    const target=el("strong",staff?"Client conversations":"Message our team");
    body.append(el("hr"),threads,target,log,input,send,note);
    const choose=(id,email)=>{
      if(busy)return;
      channel="/chat/"+id+"/";target.textContent=email;
      log.replaceChildren();input.value="";update();
    };
    async function update(message=""){
      if(busy)return;
      busy=true;send.disabled=true;
      const url=channel;
      try{
        const res=await fetch(url,message?{method:"POST",headers:{"X-CSRFToken":token()},body:new URLSearchParams({message})}:{cache:"no-store"});
        if(!res.ok)throw Error();
        const data=await res.json();
        if(url!==channel)return;
        if(data.threads){
          threads.replaceChildren();
          data.threads.forEach(t=>threads.append(button(t.email,()=>choose(t.id,t.email))));
          note.textContent=data.threads.length?"Choose a conversation.":"No messages yet.";
          input.hidden=send.hidden=true;
        }else{
          input.hidden=send.hidden=false;
          if(message && input.value.trim()===message)input.value="";
          if(String(data.messages.at(-1)?.id)!==log.dataset.latest){
            log.replaceChildren();
            for(const m of data.messages){
              const mine=m.staff===staff;
              log.append(el("p",(mine?"You":staff?"Customer":"FindCars")+" · "+m.text,mine?"fc-mine":""));
            }
            log.dataset.latest=String(data.messages.at(-1)?.id);
            log.scrollTop=log.scrollHeight;
          }
          note.textContent="Sandbox · Sample details only. Replies may take time.";
        }
      }catch{note.textContent="Chat unavailable. Check your connection or sign in again."}
      finally{busy=false;send.disabled=false}
    }
    if(staff)body.prepend(button("All conversations",()=>{if(busy)return;channel="/chat/";target.textContent="Client conversations";log.replaceChildren();delete log.dataset.latest;input.value="";update()}));
    launch.onclick=()=>{chat.showModal();update();timer=setInterval(()=>update(),4000)};
    document.querySelectorAll("[data-help]").forEach(b=>b.onclick=launch.onclick);
    chat.onclose=()=>clearInterval(timer);
  }
})();
