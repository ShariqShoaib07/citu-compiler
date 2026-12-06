/* Citu's personality. RULE: the real compiler error is always shown first;
   these lines only add humour and a beginner-friendly explanation after it. */
(function () {
  const pick = (a) => a[Math.floor(Math.random() * a.length)];

  const WELCOME = [
    'Kya scene hai, coder?',
    'Aaj kiski debugging karni hai?',
    'Code likho, history banao.',
    'Syntax police is watching you.',
    'Semicolon bhoolna mana hai... waise Citu mein zaroori nahi!',
    'Chai pi li? Ab compile karo.'
  ];

  const BUBBLES = {
    idle: ['Code likho, history banao.', 'RUN dabao, main dekh raha hoon.', 'Koi example chuno ya apna likho.'],
    thinking: ['Soch raha hoon...', 'Lexer se VM tak safar shuru!', 'Ruko zara, compile ho raha hai...'],
    success: ['OYE HOYE! Code chal gaya!', 'Zabardast! Zero errors.', 'Compiler khush, Citu khush!'],
    optimized: ['Extra code ki chhutti!', 'Optimizers ne kachra saaf kar diya.'],
    debug: ['Chalo, ek ek location ghoomte hain.', 'Professor Citu class shuru kar raha hai.']
  };

  /* Per compiler message key: where it happens, a short roast, and a plain explanation. */
  const ERRORS = {
    lex_char: {
      roast: ['Ye kya likh diya? Ye harf Citu ko nahi aata.'],
      explain: 'Lexer ko aisa character mila jo Citu ki zubaan mein hota hi nahi (jaise @ ya #). Usay hata do ya sahi symbol likho.'
    },
    lex_equals: {
      roast: ["'=' ko wapas bhejo, yahan 'medalo' chalta hai!"],
      explain: "Citu mein assignment ke liye '=' nahi, 'medalo' likhte hain. Masalan: x medalo 5;"
    },
    expected: {
      roast: ['Syntax police ne rok liya.', 'Bhai, syntax ki izzat kar lo.'],
      explain: "Parser ko is jagah koi aur cheez chahiye thi (jaise ')' ya ';' ya 'shuro'), lekin kuch aur mil gaya. Brackets aur punctuation dobara check karo."
    },
    stray_khatam: {
      roast: ["'khatam' akela reh gaya. Iska 'shuro' kahan hai?"],
      explain: "Har 'khatam' ek 'shuro' ko band karta hai. Ya to upar 'shuro' likhna bhool gaye, ya 'khatam' zyada likh diya."
    },
    stray_magar: {
      roast: ["'magar' bina 'agar' ke? Aisa nahi chalta."],
      explain: "'magar' (else) hamesha 'agar' (if) ke blocks ke foran baad aata hai."
    },
    need_name: {
      roast: ['Type likh diya, naam kon likhega?'],
      explain: 'int32 ke baad variable ka naam chahiye. Masalan: int32 x;'
    },
    missing_khatam: {
      roast: ["Syntax police ne rok liya: 'khatam' kahan hai?", 'Block khola, band karna bhool gaye!'],
      explain: "Har 'shuro' ko ek 'khatam' chahiye. Compiler file ke akhir tak dhoondta raha lekin 'khatam' nahi mila."
    },
    bad_expr: {
      roast: ['Ye expression ke beech mein kya aa gaya?'],
      explain: 'Hisaab (expression) ke beech mein aisa token aa gaya jahan number, variable ya bracket hona chahiye tha.'
    },
    sem_undecl: {
      roast: ['Ye banda hai kaun?', 'Ye variable kahan se tapak gaya?', 'Bhai, variable declare toh kar lo.'],
      explain: "Variable istemal karne se pehle 'int32 naam;' likh kar declare karna zaroori hai. Spelling bhi check karo, aur ye bhi ke variable apne block ke bahar zinda nahi rehta."
    },
    sem_redecl: {
      roast: ['Ek hi naam do baar? Identity crisis!'],
      explain: 'Ek scope (block) mein ek naam sirf ek baar declare ho sakta hai. Doosre block ke andar naya x banana theek hai, lekin usi block mein nahi.'
    },
    sem_div0: {
      roast: ['Maths ne resign kar diya.', 'Maths department is disappointed.'],
      explain: 'Compiler ne dekh liya ke tum kisi cheez ko seedha 0 se taqseem (/ ya %) kar rahe ho. Ye hamesha ghalat hai.'
    },
    sem_init: {
      roast: ['Maths department is disappointed.'],
      explain: 'Variable ki type aur jo value tum de rahe ho, unka match nahi ho raha.'
    },
    sem_assign: {
      roast: ['Maths department is disappointed.'],
      explain: 'Is variable mein aisi value assign nahi ho sakti jo uski type se match na kare.'
    },
    sem_op: {
      roast: ['Maths department is disappointed.'],
      explain: 'Ye operator sirf numbers par chalta hai.'
    },
    sem_neg: {
      roast: ['Minus sirf numbers ke saath achha lagta hai.'],
      explain: "Unary '-' sirf number par lagta hai."
    },
    rt_div0: {
      roast: ['Maths ne resign kar diya.'],
      explain: 'Program chalte waqt kisi variable ki value 0 thi aur tum ne usse taqseem kar diya. Compiler ye pehle nahi pakad sakta tha, kyunke value run time par pata chali.'
    },
    rt_steps: {
      roast: ['Main yahin phas gaya hoon. Bachao!'],
      explain: "Loop ki shart kabhi ghalat nahi hui, isliye program kabhi khatam nahi hota. VM ne 200,000 steps ke baad rok diya. Loop ke andar variable badalna mat bhoolo (jaise i medalo i + 1;)."
    },
    link: {
      roast: ['Connection wala ko line nahi mili.'],
      explain: 'Linker ko koi symbol nahi mila jo program ko chahiye tha.'
    },
    too_long: {
      roast: ['Itna lamba program? Ye arcade hai, novel nahi.'],
      explain: 'Program ki lambai ki hadd 20,000 characters hai.'
    },
    too_deep: {
      roast: ['Brackets ke andar brackets ke andar brackets...'],
      explain: 'Program bohat zyada nested hai.'
    },
    unknown: {
      roast: ['Ye ghalti to mere bhi paas se guzar gayi.'],
      explain: 'Upar ka asli compiler message dekho.'
    }
  };

  const STAGE_COURT = {
    lexer: 'Token Ki Dukaan', parser: 'Syntax Police Station', semantic: 'Logic Ka Ustaad',
    linker: 'Connection Wala', vm: 'Execution Ground'
  };

  window.Roasts = { pick, WELCOME, BUBBLES, ERRORS, STAGE_COURT };
})();
