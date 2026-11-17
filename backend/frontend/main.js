const botaoSair = document.getElementById("sair");
const botao = document.getElementById("carregar-pessoas");
const mensagem = document.getElementById("mensagem");
const lista = document.getElementById("lista-pessoas");
const formulario = document.getElementById("form-pessoa");
const campoNome = document.getElementById("nome");
const campoTelefone = document.getElementById("telefone");
const botaoCadastrar = formulario.querySelector('button[type="submit"]');
const botaoCancelar = document.getElementById("cancelar-edicao");
const areaLogin = document.getElementById("area-login");
const areaPessoas = document.getElementById("area-pessoas");
const formularioLogin = document.getElementById("form-login");
const campoUsuarioLogin = document.getElementById("usuario-login");
const campoSenhaLogin = document.getElementById("senha-login");
const mensagemLogin = document.getElementById("mensagem-login");
const botaoEntrar = formularioLogin.querySelector('button[type="submit"]');

let csrfToken = null;
let pessoaEmEdicao = null;

function voltarParaLogin() {
    csrfToken = null;
    pessoaEmEdicao = null;

    formulario.reset();
    formularioLogin.reset();
    lista.replaceChildren();

    botaoCadastrar.textContent = "Cadastrar pessoa";
    botaoCancelar.hidden = true;
    mensagem.textContent = "";

    areaPessoas.hidden = true;
    areaLogin.hidden = false;
    mensagemLogin.textContent =
        "Sua sessão expirou ou foi encerrada. Entre novamente.";

    campoUsuarioLogin.focus();
}

async function requisitarAPI(url, opcoes = {}) {
    const resposta = await fetch(url, opcoes);

    if (resposta.status === 401) {
        voltarParaLogin();
        throw new Error("Sessão inválida ou expirada.");
    }

    return resposta;
}

//Função para carregarPessoas da tabela
async function carregarPessoas() {
    mensagem.textContent = "Carregando pessoas...";

    try {
        //const resposta = await fetch("/pessoas");
        const resposta = await requisitarAPI("/pessoas");

        if (!resposta.ok) {
            throw new Error(`Erro HTTP ${resposta.status}`);
        }

        const pessoas = await resposta.json();
        //Limpa a lista para não duplicar os itens a cada clique
        lista.replaceChildren();

        // Cria uma linha com os dados e um botão Editar.
        for (const pessoa of pessoas) {
            const item = document.createElement("li");
            item.classList.add(
                "list-group-item",
                "d-flex",
                "justify-content-between",
                "align-items-center",
                "gap-3"
            );

            // Separa o texto do botão dentro da mesma linha.
            const texto = document.createElement("span");
            texto.textContent =
                `${pessoa.id} - ${pessoa.nome} - ${pessoa.telefone}`;

            //Insere o botão de Editar    
            const botaoEditar = document.createElement("button");
            botaoEditar.type = "button";
            botaoEditar.classList.add("btn", "btn-outline-primary", "btn-sm");
            botaoEditar.textContent = "Editar";

            botaoEditar.addEventListener("click", function () {
                pessoaEmEdicao = pessoa.id;
                botaoCadastrar.textContent = "Salvar alterações";
                botaoCancelar.hidden = false;
                campoNome.value = pessoa.nome;
                campoTelefone.value = pessoa.telefone;

                mensagem.textContent =
                    `Editando a pessoa ${pessoa.id}`;

                campoNome.focus();
            });

            //Insere o botão de excluir registro
            const botaoExcluir = document.createElement("button");
            botaoExcluir.type = "button";
            botaoExcluir.classList.add("btn", "btn-outline-danger", "btn-sm");
            botaoExcluir.textContent = "Excluir";

            botaoExcluir.addEventListener("click", async function () {
                //Impede exclusões enquanto um cadastro ou edição está sendo enviado
                if (botaoCadastrar.disabled) return;

                const confirmou = window.confirm(
                    `Excluir a pessoa ${pessoa.id} - ${pessoa.nome}?`
                );

                if (!confirmou) return;

                botaoExcluir.disabled = true;
                mensagem.textContent = "Excluindo pessoa...";

                try {
                    /*
                    const resposta = await fetch(`/pessoas/${pessoa.id}`, {
                        method: "DELETE",
                        headers: {
                            "X-CSRF-Token": csrfToken
                        }
                    });
                    */

                    const resposta = await requisitarAPI(`/pessoas/${pessoa.id}`, {
                        method: "DELETE",
                        headers: {
                            "X-CSRF-Token": csrfToken
                        }
                    });

                    if (!resposta.ok) throw new Error(`Erro HTTP ${resposta.status}`);

                    //Se excluímos a pessoa em edição, restaura o formulario.
                    if (pessoaEmEdicao === pessoa.id) {
                        formulario.reset();
                        pessoaEmEdicao = null;
                        botaoCadastrar.textContent = "Cadastrar pessoa";
                        botaoCancelar.hidden = true;
                    }

                    const listaAtualizada = await carregarPessoas();

                    mensagem.textContent = listaAtualizada
                        ? `Pessoa com ID ${pessoa.id} excluída. Lista Atualizada.`
                        : `Pessoa com ID ${pessoa.id} excluída, mas não foi possível atualizar a lista. Clique em Carregar pessoas.`;

                } catch (erro) {
                    console.error(erro);
                    mensagem.textContent =
                        "Não foi possível confirmar a exclusão. Consulte a lista antes de tentar novamente.";
                } finally {
                    botaoExcluir.disabled = false;
                }

            });

            // Agrupa os botões lado a lado.
            const acoes = document.createElement("div");
            acoes.classList.add("d-flex", "gap-2", "flex-shrink-0");

            acoes.appendChild(botaoEditar);
            acoes.appendChild(botaoExcluir);

            item.appendChild(texto);
            item.appendChild(acoes);
            lista.appendChild(item);
        }

        console.log(pessoas);
        mensagem.textContent = `${pessoas.length} pessoa(s) nesta consulta.`;

        return true; // Informa que a consulta terminou com sucesso.
    } catch (erro) {
        console.error(erro);
        mensagem.textContent = "Não foi possível carregar as pessoas.";
        return false; // Informa que a consulta falhou.
    }
}

// Executa a função quando o botão recebe um clique.
botao.addEventListener("click", carregarPessoas);


//Botão de limpar o formulario
botaoCancelar.addEventListener("click", function () {
    formulario.reset();
    pessoaEmEdicao = null;
    botaoCadastrar.textContent = "Cadastrar pessoa";
    botaoCancelar.hidden = true;

    mensagem.textContent = "Edição cancelada.";
    campoNome.focus();
});


//Envio do novo registro ou edição do registro
formulario.addEventListener("submit", async function (evento) {
    //Impede o envio tradicional, que recarregaria a pagina.
    evento.preventDefault();

    const dados = {
        nome: campoNome.value.trim(),
        telefone: campoTelefone.value.trim()
    };

    if (!dados.nome || !dados.telefone) {
        mensagem.textContent = "Preencha o nome e o telefone.";
        return;
    }

    //Guarda qual operação será realizada nete envio
    const editando = pessoaEmEdicao !== null;

    const url = editando
        ? `/pessoas/${pessoaEmEdicao}`
        : "/pessoas";

    const metodo = editando ? "PUT" : "POST";

    botaoCadastrar.disabled = true;
    botaoCancelar.disabled = true;

    mensagem.textContent = editando
        ? "Salvando alterações..."
        : "Cadastrando...";

    try {
        /*
        const resposta = await fetch(url, {
            method: metodo,
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            },
            body: JSON.stringify(dados)
        });
        */
        const resposta = await requisitarAPI(url, {
            method: metodo,
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            },
            body: JSON.stringify(dados)
        });

        if (!resposta.ok) {
            throw new Error(`Erro HTTP ${resposta.status}`);
        }

        const pessoa = await resposta.json();

        //Após sucesso, retorna ao modo de cadastro.
        formulario.reset();
        pessoaEmEdicao = null;
        botaoCadastrar.textContent = "Cadastrar Pessoa";
        botaoCancelar.hidden = true;

        // Consulta novamente a API e atualiza a lista na tela.
        const listaAtualizada = await carregarPessoas();

        const resultado = editando
            ? `Pessoa com ID ${pessoa.id} atualizada.`
            : `Pessoa cadastrada com ID  ${pessoa.id}.`;

        mensagem.textContent = listaAtualizada
            ? `${resultado} Lista Atualizada.`
            : `${resultado} Não foi possível atualizar a lista. Clique em carregar pessoas.`;


    } catch (erro) {
        console.error(erro);
        mensagem.textContent =
            "Não foi possível confirmar a operação. Consulte a lista antes de tentar novamente.";
    } finally {
        botaoCadastrar.disabled = false;
        botaoCancelar.disabled = false;
    }
});

//Envia o login
formularioLogin.addEventListener("submit", async function (evento) {
    evento.preventDefault();

    botaoEntrar.disabled = true;
    mensagemLogin.textContent = "Entrando...";

    try {
        const resposta = await fetch("/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Login-Request": "1"
            },
            body: JSON.stringify({
                usuario: campoUsuarioLogin.value,
                senha: campoSenhaLogin.value
            })
        });

        /*
        if (!resposta.ok) {
            mensagemLogin.textContent = resposta.status === 401
                ? "Usuário ou senha inválidos."
                : "Não foi possível entrar. Tente novamente.";
            return;
        }

        */
        if (!resposta.ok) {
            if (resposta.status === 401) {
                mensagemLogin.textContent = "Usuário ou senha inválidos.";
            } else if (resposta.status === 429) {
                const espera = resposta.headers.get("Retry-After");
                mensagemLogin.textContent =
                    `Muitas tentativas. Aguarde ${espera} segundos e tente novamente.`;
            } else {
                mensagemLogin.textContent =
                    "Não foi possível entrar. Tente novamente.";
            }
        
            return;
        }


        const dados = await resposta.json();
        csrfToken = dados.csrf_token;

        formularioLogin.reset();
        areaLogin.hidden = true;
        areaPessoas.hidden = false;
        mensagemLogin.textContent = "";

        //await carregarPessoas();
        if (await carregarPessoas()) {
            areaLogin.hidden = true;
            areaPessoas.hidden = false;
        }

    } catch (erro) {
        console.error(erro);
        mensagemLogin.textContent =
            "Não foi possível confirmar o login. Tente novamente.";
    } finally {
        campoSenhaLogin.value = "";
        botaoEntrar.disabled = false;
    }
});

botaoSair.addEventListener("click", async function () {
    // Aguarda o término de um cadastro ou edição antes de sair.
    if (botaoCadastrar.disabled) {
        mensagem.textContent = "Aguarde a operação terminar antes de sair.";
        return;
    }

    botaoSair.disabled = true;

    try {
        const resposta = await fetch("/logout", {
            method: "POST",
            headers: {
                "X-CSRF-Token": csrfToken
            }
        });

        // Se a sessão já expirou, também retorna à tela de login.
        if (!resposta.ok && resposta.status !== 401) {
            throw new Error(`Erro HTTP ${resposta.status}`);
        }

        csrfToken = null;
        pessoaEmEdicao = null;

        formulario.reset();
        formularioLogin.reset();
        lista.replaceChildren();

        botaoCadastrar.textContent = "Cadastrar pessoa";
        botaoCancelar.hidden = true;
        mensagem.textContent = "";

        areaPessoas.hidden = true;
        areaLogin.hidden = false;
        mensagemLogin.textContent = "Você saiu. Entre novamente para acessar.";
        campoUsuarioLogin.focus();

    } catch (erro) {
        console.error(erro);
        mensagem.textContent =
            "Não foi possível confirmar a saída. Tente novamente.";
    } finally {
        botaoSair.disabled = false;
    }
});

async function recuperarSessao() {
    // Oculta os formulários enquanto verifica a sessão.
    areaLogin.hidden = true;
    areaPessoas.hidden = true;
    botaoEntrar.disabled = true;
    mensagemLogin.textContent = "Verificando sessão...";

    try {
        const resposta = await fetch("/sessao", {
            cache: "no-store"
        });

        // Não existe sessão válida: apresenta o login.
        if (resposta.status === 401) {
            csrfToken = null;
            areaLogin.hidden = false;
            mensagemLogin.textContent = "";
            return;
        }

        if (!resposta.ok) {
            throw new Error(`Erro HTTP ${resposta.status}`);
        }

        const dados = await resposta.json();
        csrfToken = dados.csrf_token;

        areaPessoas.hidden = false;
        mensagemLogin.textContent = "";

        //await carregarPessoas();
        if (await carregarPessoas()) {
            areaLogin.hidden = true;
            areaPessoas.hidden = false;
        }

    } catch (erro) {
        console.error(erro);
        csrfToken = null;
        areaLogin.hidden = false;
        mensagemLogin.textContent =
            "Não foi possível verificar a sessão. Tente entrar novamente.";
    } finally {
        botaoEntrar.disabled = false;
    }
}

// Executa a verificação ao carregar este arquivo.
recuperarSessao();