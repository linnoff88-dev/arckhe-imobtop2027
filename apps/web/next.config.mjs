// O painel fala com a API pelo mesmo domínio (/api/*), então o cookie de sessão vale nos dois.
const API = process.env.API_URL || `http://127.0.0.1:${process.env.API_PORTA || 8740}`;
export default {
  async rewrites() {
    return [{ source: "/api/:caminho*", destination: `${API}/:caminho*` }];
  },
};
