/* Widget de chat da imobiliária. Uso no site do cliente:
   <script src="https://API/canal/site/widget.js" data-chave="CHAVE_DO_WIDGET" data-api="https://API" defer></script>
   Sem dependências; texto do servidor é inserido como TEXTO (nunca como HTML). */
(function () {
  var s = document.currentScript;
  var chave = s.getAttribute("data-chave"), api = (s.getAttribute("data-api") || "").replace(/\/$/, "");
  var titulo = s.getAttribute("data-titulo") || "Fale com a imobiliária";
  var k = "imob_sessao_" + chave, sessao = localStorage.getItem(k);
  if (!sessao) {
    sessao = Array.from(crypto.getRandomValues(new Uint8Array(16))).map(function (b) { return b.toString(16).padStart(2, "0"); }).join("");
    localStorage.setItem(k, sessao);
  }
  var ultimo = 0, aberto = false, timer = null;
  var css = "#imobw{position:fixed;right:16px;bottom:16px;z-index:2147483000;font:15px/1.45 system-ui,sans-serif}" +
    "#imobw button.abre{background:#FACC15;color:#1a1206;border:1px solid #EAB308;border-radius:999px;padding:12px 18px;font-weight:600;cursor:pointer}" +
    "#imobw .caixa{display:none;width:min(360px,calc(100vw - 32px));height:min(520px,calc(100vh - 100px));background:#fff;border:1px solid #e4e4e0;border-radius:14px;flex-direction:column;overflow:hidden}" +
    "#imobw .topo{background:#0c0c10;color:#fff;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}" +
    "#imobw .topo button{background:none;border:0;color:#fff;font-size:20px;cursor:pointer}" +
    "#imobw .msgs{flex:1;overflow:auto;padding:10px;display:flex;flex-direction:column;gap:6px;background:#f7f7f5}" +
    "#imobw .m{max-width:85%;padding:8px 10px;border-radius:12px;white-space:pre-wrap;word-wrap:break-word}" +
    "#imobw .entrada{align-self:flex-end;background:#FEF9C3}#imobw .saida{align-self:flex-start;background:#fff;border:1px solid #e4e4e0}" +
    "#imobw form{display:flex;border-top:1px solid #e4e4e0}#imobw input{flex:1;border:0;padding:12px;font:inherit}" +
    "#imobw form button{border:0;background:#FACC15;color:#1a1206;padding:0 14px;font-weight:600;cursor:pointer}";
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  var raiz = document.createElement("div"); raiz.id = "imobw";
  raiz.innerHTML = '<div class="caixa" role="dialog" aria-label=""><div class="topo"><strong></strong>' +
    '<button type="button" aria-label="Fechar">×</button></div><div class="msgs" aria-live="polite"></div>' +
    '<form><input aria-label="Sua mensagem" placeholder="Escreva sua mensagem" maxlength="2000" required>' +
    '<button type="submit">Enviar</button></form></div><button class="abre" type="button"></button>';
  document.body.appendChild(raiz);
  var caixa = raiz.querySelector(".caixa"), msgs = raiz.querySelector(".msgs"), campo = raiz.querySelector("input");
  raiz.querySelector(".topo strong").textContent = titulo;
  caixa.setAttribute("aria-label", titulo);
  var abre = raiz.querySelector("button.abre"); abre.textContent = titulo;
  function mostra(m) {
    var d = document.createElement("div"); d.className = "m " + m.direcao; d.textContent = m.texto;
    msgs.appendChild(d); msgs.scrollTop = msgs.scrollHeight;
  }
  function busca() {
    fetch(api + "/canal/site/" + chave + "/mensagens?sessao=" + sessao + "&depois=" + ultimo)
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (l) { l.forEach(function (m) { ultimo = Math.max(ultimo, m.id); mostra(m); }); })
      .catch(function () {});
  }
  function alterna(v) {
    aberto = v; caixa.style.display = v ? "flex" : "none"; abre.style.display = v ? "none" : "inline-block";
    clearInterval(timer); if (v) { busca(); timer = setInterval(busca, 2500); campo.focus(); }
  }
  abre.onclick = function () { alterna(true); };
  raiz.querySelector(".topo button").onclick = function () { alterna(false); };
  raiz.querySelector("form").onsubmit = function (e) {
    e.preventDefault(); var t = campo.value.trim(); if (!t) return; campo.value = "";
    fetch(api + "/canal/site/" + chave + "/mensagens", { method: "POST", headers: { "Content-Type": "text/plain" },
      body: JSON.stringify({ sessao: sessao, texto: t, id: Date.now() + "-" + Math.random().toString(16).slice(2) }) })
      .then(function () { setTimeout(busca, 600); });
  };
})();
