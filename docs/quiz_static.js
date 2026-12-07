/* 心境书签 · 纯静态线上体验版数据（全简体中文，零后端依赖） */
"use strict";
window.QUIZ_STATIC = {
  "ENTRY": {
    "q": "此刻，哪一个词，让你想多停一会儿？",
    "audio": "audio/v00.mp3",
    "options": [
      {
        "word": "行路",
        "sub": "还在路上，前面不太看得清",
        "theme": "行路"
      },
      {
        "word": "归处",
        "sub": "想找个地方，让心安放下来",
        "theme": "归处"
      },
      {
        "word": "相逢",
        "sub": "有一个人，一直放在心上",
        "theme": "相逢"
      },
      {
        "word": "观心",
        "sub": "有些心事，想安静地看一看",
        "theme": "观心"
      }
    ]
  },
  "SETS": {
    "行路": [
      {
        "title": "启程",
        "intro": "你要出一趟远门。路很长，前面的样子，你还看不太清。",
        "introAudio": "audio/v01.mp3",
        "questions": [
          {
            "q": "沿路的两旁，长着什么？",
            "audio": "audio/v02.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "一片竹林，风一吹，弯了又直起来",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              },
              {
                "text": "一排垂柳，枝条轻轻拂过你的肩",
                "elem": "柳",
                "layer": "layers/plant_4.png"
              },
              {
                "text": "崖边一棵老松，独自站了很多年",
                "elem": "松",
                "layer": "layers/plant_5.png"
              },
              {
                "text": "一大片芦苇，风往哪吹就往哪弯",
                "elem": "芦苇",
                "layer": "layers/plant_3.png"
              }
            ]
          },
          {
            "q": "出发前，你发现行囊有点重。你会怎么办？",
            "audio": "audio/v03.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "不拿出来，重一点也扛得动",
                "elem": null,
                "layer": null
              },
              {
                "text": "里面多半是替别人带的，不好拿出来",
                "elem": null,
                "layer": null
              },
              {
                "text": "要是路上有人能帮忙分一点就好了",
                "elem": null,
                "layer": null
              },
              {
                "text": "打开来，只留下真正需要的",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "你出发的时候，天是什么样子？",
            "audio": "audio/v04.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "天刚亮，霞光把路照得很清楚",
                "elem": "朝霞",
                "layer": "layers/sky_3.png"
              },
              {
                "text": "云走得很快，像在催你上路",
                "elem": "流云",
                "layer": "layers/sky_2.png"
              },
              {
                "text": "下着细雨，你还是出门了",
                "elem": "细雨",
                "layer": "layers/sky_6.png"
              },
              {
                "text": "夜里，只有月亮照着脚下",
                "elem": "明月",
                "layer": "layers/sky_1.png"
              }
            ]
          },
          {
            "q": "走到一个岔路口，两边都看不见尽头。你会？",
            "audio": "audio/v05.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "先停下来，把两条路都想清楚再走",
                "elem": null,
                "layer": null
              },
              {
                "text": "选一条就走，不再回头看",
                "elem": null,
                "layer": null
              },
              {
                "text": "等一等，看有没有人经过，问一问",
                "elem": null,
                "layer": null
              },
              {
                "text": "随便选一条，走着走着就知道了",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "走累了，你在哪里歇了一会儿？",
            "audio": "audio/v06.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "路边一块晒暖的石头，躺下看天",
                "elem": "石",
                "layer": "layers/ground_0.png"
              },
              {
                "text": "山腰的小亭子，有人坐着，你也坐下",
                "elem": "小亭",
                "layer": "layers/ground_1.png"
              },
              {
                "text": "溪上一座小桥，看水从脚下流走",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              },
              {
                "text": "路边的茶摊，一碗热茶慢慢喝",
                "elem": "茶具",
                "layer": "layers/ground_3.png"
              }
            ]
          },
          {
            "q": "歇脚时，有什么陪了你一段路？",
            "audio": "audio/v07.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "一只燕子，忽前忽后，像在带路",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一行归鸟，和你往同一个方向",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              },
              {
                "text": "一只蝴蝶，你停下，它也停下",
                "elem": "蝴蝶",
                "layer": "layers/creature_2.png"
              },
              {
                "text": "一只红蜻蜓，落在你的行囊上",
                "elem": "红蜻蜓",
                "layer": "layers/creature_1.png"
              }
            ]
          }
        ]
      },
      {
        "title": "渡口",
        "intro": "你走到一处渡口。过了这条河，就是另一段路了。",
        "introAudio": "audio/v08.mp3",
        "questions": [
          {
            "q": "渡口边长着什么？",
            "audio": "audio/v09.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "几棵老柳，枝条垂进了水里",
                "elem": "柳",
                "layer": "layers/plant_4.png"
              },
              {
                "text": "大片芦苇，芦花白了头",
                "elem": "芦苇",
                "layer": "layers/plant_3.png"
              },
              {
                "text": "一池荷，花开在最靠近水的地方",
                "elem": "荷",
                "layer": "layers/plant_6.png"
              },
              {
                "text": "几竿瘦竹，斜斜地向对岸探过去",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              }
            ]
          },
          {
            "q": "船刚开走，你只差了一步。望着它远去，你心里想的是？",
            "audio": "audio/v10.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "没关系，我一个人再等一班",
                "elem": null,
                "layer": null
              },
              {
                "text": "刚才停下来帮了别人，我不后悔",
                "elem": null,
                "layer": null
              },
              {
                "text": "真希望船上有人回头，看我一眼",
                "elem": null,
                "layer": null
              },
              {
                "text": "错过就错过吧，下一班有下一班的风景",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "等船的时候，天色慢慢变了：",
            "audio": "audio/v11.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "江面泛白，东边一片红霞",
                "elem": "朝霞",
                "layer": "layers/sky_3.png"
              },
              {
                "text": "下起细雨，江上起了雾",
                "elem": "细雨",
                "layer": "layers/sky_6.png"
              },
              {
                "text": "太阳一点一点沉进江里",
                "elem": "夕阳",
                "layer": "layers/sky_0.png"
              },
              {
                "text": "月亮升起来，江上一片银",
                "elem": "明月",
                "layer": "layers/sky_1.png"
              }
            ]
          },
          {
            "q": "上了船，你回头望着来时的岸。那里有什么让你放不下？",
            "audio": "audio/v12.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "一个还没好好说再见的人",
                "elem": null,
                "layer": null
              },
              {
                "text": "一件做到一半的事",
                "elem": null,
                "layer": null
              },
              {
                "text": "从前那个更勇敢的自己",
                "elem": null,
                "layer": null
              },
              {
                "text": "没有了，该带的都带上了",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "船到江心，水面上出现了什么？",
            "audio": "audio/v13.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "两只燕子，贴着水面飞",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一只白鹤，从江心飞起",
                "elem": "鹤",
                "layer": "layers/creature_5.png"
              },
              {
                "text": "两尾红鱼，跟着船游",
                "elem": "游鱼",
                "layer": "layers/creature_4.png"
              },
              {
                "text": "一行归鸟，往对岸飞去",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              }
            ]
          },
          {
            "q": "靠岸前，你最后看见的是？",
            "audio": "audio/v14.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "一位戴斗笠的渔人，在船头静静垂钓",
                "elem": "小舟",
                "layer": "layers/ground_2.png"
              },
              {
                "text": "一圈一圈的水纹，和远处淡淡的山",
                "elem": "涟漪",
                "layer": "layers/ground_5.png"
              },
              {
                "text": "一座小桥，桥上有人正往前走",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              },
              {
                "text": "岸边一块石头，被水磨得很圆",
                "elem": "石",
                "layer": "layers/ground_0.png"
              }
            ]
          }
        ]
      }
    ],
    "归处": [
      {
        "title": "回家",
        "intro": "忙了一整天，你终于走到家门口。",
        "introAudio": "audio/v15.mp3",
        "questions": [
          {
            "q": "你家门口，种着什么？",
            "audio": "audio/v16.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "一盆兰，不声不响地开了",
                "elem": "兰",
                "layer": "layers/plant_1.png"
              },
              {
                "text": "院角一枝梅，冷天里也开着",
                "elem": "梅",
                "layer": "layers/plant_2.png"
              },
              {
                "text": "墙上爬满紫藤，一串一串垂下来",
                "elem": "紫藤",
                "layer": "layers/plant_7.png"
              },
              {
                "text": "门前一丛菊，像在等你回来",
                "elem": "菊",
                "layer": "layers/plant_8.png"
              }
            ]
          },
          {
            "q": "推开门，屋里没有人。那一刻，你心里是？",
            "audio": "audio/v17.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "松了一口气，终于不用再说话了",
                "elem": null,
                "layer": null
              },
              {
                "text": "先想到家里还有什么事要做",
                "elem": null,
                "layer": null
              },
              {
                "text": "有点空，希望有人问一句「累不累」",
                "elem": null,
                "layer": null
              },
              {
                "text": "先坐下来，什么也不做，待一会儿",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "坐下来，你看见窗外的天：",
            "audio": "audio/v18.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "晚霞把巷口染红了",
                "elem": "夕阳",
                "layer": "layers/sky_0.png"
              },
              {
                "text": "月亮已经挂在屋檐上",
                "elem": "明月",
                "layer": "layers/sky_1.png"
              },
              {
                "text": "一弯新月，细得像眉",
                "elem": "新月",
                "layer": "layers/sky_4.png"
              },
              {
                "text": "星星一颗一颗亮起来",
                "elem": "星斗",
                "layer": "layers/sky_5.png"
              }
            ]
          },
          {
            "q": "今晚，如果只能留一盏灯，你会留在哪里？",
            "audio": "audio/v19.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "门口，给还没回来的人",
                "elem": null,
                "layer": null
              },
              {
                "text": "书桌上，还有一点事想做完",
                "elem": null,
                "layer": null
              },
              {
                "text": "床边，留给自己",
                "elem": null,
                "layer": null
              },
              {
                "text": "不留了，让月光照进来",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "窗外，什么也在这时候回来了？",
            "audio": "audio/v20.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "屋檐下那窝燕子",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一群鸟，落回对面的树上",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              },
              {
                "text": "院子里亮起几点萤火",
                "elem": "萤火",
                "layer": "layers/creature_6.png"
              },
              {
                "text": "一只蝴蝶，停在窗台上不走",
                "elem": "蝴蝶",
                "layer": "layers/creature_2.png"
              }
            ]
          },
          {
            "q": "睡前，你最想在哪里坐一会儿？",
            "audio": "audio/v21.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "桌边，给自己泡一壶热茶",
                "elem": "茶具",
                "layer": "layers/ground_3.png"
              },
              {
                "text": "屋前的小桥上，听一会儿溪水",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              },
              {
                "text": "门口那块石头上，吹吹晚风",
                "elem": "石",
                "layer": "layers/ground_0.png"
              },
              {
                "text": "回头看一眼自己的小屋，灯还亮着",
                "elem": "茅屋",
                "layer": "layers/ground_8.png"
              }
            ]
          }
        ]
      },
      {
        "title": "一封信",
        "intro": "你要写一封信，寄给十年后的自己。",
        "introAudio": "audio/v22.mp3",
        "questions": [
          {
            "q": "你先在信封里，放了一样东西：",
            "audio": "audio/v23.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "一根松针，十年后也还是绿的",
                "elem": "松",
                "layer": "layers/plant_5.png"
              },
              {
                "text": "一片兰叶，细细长长的",
                "elem": "兰",
                "layer": "layers/plant_1.png"
              },
              {
                "text": "一瓣菊花，留住秋天的颜色",
                "elem": "菊",
                "layer": "layers/plant_8.png"
              },
              {
                "text": "一小段竹枝，带着一个节",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              }
            ]
          },
          {
            "q": "提笔的时候，你最想先告诉未来的自己什么？",
            "audio": "audio/v24.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "这些年有些事，我一个人扛过来了",
                "elem": null,
                "layer": null
              },
              {
                "text": "那些你照顾过的人，都还好",
                "elem": null,
                "layer": null
              },
              {
                "text": "希望那时候，有人懂你",
                "elem": null,
                "layer": null
              },
              {
                "text": "不用再那么用力了",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "你在什么时候写这封信？",
            "audio": "audio/v25.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "清晨，天刚亮",
                "elem": "朝霞",
                "layer": "layers/sky_3.png"
              },
              {
                "text": "下雨天，听着雨声",
                "elem": "细雨",
                "layer": "layers/sky_6.png"
              },
              {
                "text": "深夜，窗外满天星",
                "elem": "星斗",
                "layer": "layers/sky_5.png"
              },
              {
                "text": "雨刚停，天边挂着一道虹",
                "elem": "虹",
                "layer": "layers/sky_7.png"
              }
            ]
          },
          {
            "q": "写到一半，你想起一件到现在还有点遗憾的事。你会？",
            "audio": "audio/v26.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "写进去，希望那时的我已经放下了",
                "elem": null,
                "layer": null
              },
              {
                "text": "不写，有些事不必带到十年后",
                "elem": null,
                "layer": null
              },
              {
                "text": "写一句「对不起」，给当时的自己",
                "elem": null,
                "layer": null
              },
              {
                "text": "写一句「谢谢」，那件事也教会了我",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "信封好了，窗外飞过什么？",
            "audio": "audio/v27.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "一只燕子，像要替你送信",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一只鹤，往很远的地方飞",
                "elem": "鹤",
                "layer": "layers/creature_5.png"
              },
              {
                "text": "一行鸟，排着队飞过",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              },
              {
                "text": "一只蝴蝶，越飞越高",
                "elem": "蝴蝶",
                "layer": "layers/creature_2.png"
              }
            ]
          },
          {
            "q": "这封信，你打算怎么寄出去？",
            "audio": "audio/v28.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "交给一位渔人，让他带到下游",
                "elem": "小舟",
                "layer": "layers/ground_2.png"
              },
              {
                "text": "压在院子那块大石头下面",
                "elem": "石",
                "layer": "layers/ground_0.png"
              },
              {
                "text": "先搁在茶壶旁，明天再寄",
                "elem": "茶具",
                "layer": "layers/ground_3.png"
              },
              {
                "text": "放在山腰的小亭里，等有缘人",
                "elem": "小亭",
                "layer": "layers/ground_1.png"
              }
            ]
          }
        ]
      }
    ],
    "相逢": [
      {
        "title": "故人",
        "intro": "很多年没见的老朋友，约你见一面。",
        "introAudio": "audio/v29.mp3",
        "questions": [
          {
            "q": "你们约在一个你喜欢的地方。那里长着什么？",
            "audio": "audio/v30.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "一排竹，影子落在桌上",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              },
              {
                "text": "一盆兰，店主养了很多年",
                "elem": "兰",
                "layer": "layers/plant_1.png"
              },
              {
                "text": "墙头探进来一枝梅",
                "elem": "梅",
                "layer": "layers/plant_2.png"
              },
              {
                "text": "河边一排柳，和当年一样",
                "elem": "柳",
                "layer": "layers/plant_4.png"
              }
            ]
          },
          {
            "q": "他问你：「这些年，过得好吗？」你会怎么回答？",
            "audio": "audio/v31.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "「还行，该扛的都扛过来了。」",
                "elem": null,
                "layer": null
              },
              {
                "text": "「挺好的。你呢？你还好吗？」",
                "elem": null,
                "layer": null
              },
              {
                "text": "「其实……有好多话，一直想找人说。」",
                "elem": null,
                "layer": null
              },
              {
                "text": "「就那样吧，不过我很喜欢现在。」",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "见面那天，天是什么样子？",
            "audio": "audio/v32.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "下着小雨",
                "elem": "细雨",
                "layer": "layers/sky_6.png"
              },
              {
                "text": "黄昏，晚霞满天",
                "elem": "夕阳",
                "layer": "layers/sky_0.png"
              },
              {
                "text": "月亮很圆",
                "elem": "明月",
                "layer": "layers/sky_1.png"
              },
              {
                "text": "夜深了，满天星星",
                "elem": "星斗",
                "layer": "layers/sky_5.png"
              }
            ]
          },
          {
            "q": "有一句话，你到最后也没说出口。它更像是？",
            "audio": "audio/v33.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "「当年，对不起。」",
                "elem": null,
                "layer": null
              },
              {
                "text": "「谢谢你，那时候在。」",
                "elem": null,
                "layer": null
              },
              {
                "text": "「我很想你。」",
                "elem": null,
                "layer": null
              },
              {
                "text": "「我们都长大了啊。」",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "聊到兴起，你们换了个地方接着聊：",
            "audio": "audio/v34.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "一家老茶馆，两杯茶续了又续",
                "elem": "茶具",
                "layer": "layers/ground_3.png"
              },
              {
                "text": "公园里的小亭子，坐到天黑",
                "elem": "小亭",
                "layer": "layers/ground_1.png"
              },
              {
                "text": "租一条小船，让它自己漂",
                "elem": "小舟",
                "layer": "layers/ground_2.png"
              },
              {
                "text": "走上河上的小桥，边走边说",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              }
            ]
          },
          {
            "q": "分别的时候，你们都注意到了什么？",
            "audio": "audio/v35.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "一只燕子，飞回了檐下",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一行鸟，往家的方向飞",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              },
              {
                "text": "水里两尾鱼，游过来又游开",
                "elem": "游鱼",
                "layer": "layers/creature_4.png"
              },
              {
                "text": "一只蝴蝶，绕着你们飞了两圈",
                "elem": "蝴蝶",
                "layer": "layers/creature_2.png"
              }
            ]
          }
        ]
      },
      {
        "title": "屋檐下",
        "intro": "傍晚一场骤雨，你和一个陌生人，躲进了同一个屋檐下。",
        "introAudio": "audio/v36.mp3",
        "questions": [
          {
            "q": "屋檐对面，雨里有什么？",
            "audio": "audio/v37.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "被雨压弯的竹，正慢慢直起来",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              },
              {
                "text": "荷叶捧着一颗雨珠，不让它掉",
                "elem": "荷",
                "layer": "layers/plant_6.png"
              },
              {
                "text": "一架紫藤，被雨洗得更紫了",
                "elem": "紫藤",
                "layer": "layers/plant_7.png"
              },
              {
                "text": "一丛兰，在雨里安安静静",
                "elem": "兰",
                "layer": "layers/plant_1.png"
              }
            ]
          },
          {
            "q": "雨一直不停，你们之间隔着一点距离。你会？",
            "audio": "audio/v38.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "各自看雨，这样的安静也挺好",
                "elem": null,
                "layer": null
              },
              {
                "text": "看他肩膀湿了，往里让了让",
                "elem": null,
                "layer": null
              },
              {
                "text": "先开口说一句：「这雨真大啊。」",
                "elem": null,
                "layer": null
              },
              {
                "text": "不刻意做什么，等雨自己停",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "雨停了，天上出现了什么？",
            "audio": "audio/v39.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "一道彩虹，挂在屋顶上",
                "elem": "虹",
                "layer": "layers/sky_7.png"
              },
              {
                "text": "云散得很快，一团一团往远处走",
                "elem": "流云",
                "layer": "layers/sky_2.png"
              },
              {
                "text": "太阳从云缝里落下去",
                "elem": "夕阳",
                "layer": "layers/sky_0.png"
              },
              {
                "text": "月亮出来了，水洼都亮了",
                "elem": "明月",
                "layer": "layers/sky_1.png"
              }
            ]
          },
          {
            "q": "他要走了。你希望他记得你什么？",
            "audio": "audio/v40.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "什么都不用记得",
                "elem": null,
                "layer": null
              },
              {
                "text": "记得有人陪他等过一场雨",
                "elem": null,
                "layer": null
              },
              {
                "text": "记得我说过的那句话",
                "elem": null,
                "layer": null
              },
              {
                "text": "记得那天的雨，很好看",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "你们道别时，什么从眼前飞过？",
            "audio": "audio/v41.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "一只燕子，飞回檐下的巢",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一只红蜻蜓，雨后第一个出来",
                "elem": "红蜻蜓",
                "layer": "layers/creature_1.png"
              },
              {
                "text": "一只蝴蝶，抖了抖翅膀上的水",
                "elem": "蝴蝶",
                "layer": "layers/creature_2.png"
              },
              {
                "text": "一行鸟，排成一条线飞远了",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              }
            ]
          },
          {
            "q": "很多年后，你想起那个傍晚，最先浮现的是？",
            "audio": "audio/v42.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "屋檐下那块被雨淋亮的石头",
                "elem": "石",
                "layer": "layers/ground_0.png"
              },
              {
                "text": "街角茶摊，冒着热气的茶",
                "elem": "茶具",
                "layer": "layers/ground_3.png"
              },
              {
                "text": "他走过的那座小桥",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              },
              {
                "text": "地上的水洼，一圈一圈的涟漪",
                "elem": "涟漪",
                "layer": "layers/ground_5.png"
              }
            ]
          }
        ]
      }
    ],
    "观心": [
      {
        "title": "湖",
        "intro": "你一个人，在一面很静的湖边，坐了下来。",
        "introAudio": "audio/v43.mp3",
        "questions": [
          {
            "q": "湖边长着什么？",
            "audio": "audio/v44.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "一湖荷，根在泥里，花开在水上",
                "elem": "荷",
                "layer": "layers/plant_6.png"
              },
              {
                "text": "岸边的柳，枝条垂进了水里",
                "elem": "柳",
                "layer": "layers/plant_4.png"
              },
              {
                "text": "一片芦苇，把你轻轻围在中间",
                "elem": "芦苇",
                "layer": "layers/plant_3.png"
              },
              {
                "text": "一丛竹，倒影比竹子还清楚",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              }
            ]
          },
          {
            "q": "湖面很平。看着水里的倒影，你最想让它怎么样？",
            "audio": "audio/v45.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "就这样平平静静，别被看出什么",
                "elem": null,
                "layer": null
              },
              {
                "text": "照清楚一点，看看自己是不是累了",
                "elem": null,
                "layer": null
              },
              {
                "text": "要是有人在旁边，一起看就好了",
                "elem": null,
                "layer": null
              },
              {
                "text": "丢一颗石子，看它乱了，又慢慢静下来",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "湖面倒映着什么？",
            "audio": "audio/v46.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "一轮月亮，一动不动",
                "elem": "明月",
                "layer": "layers/sky_1.png"
              },
              {
                "text": "一弯新月，细细的",
                "elem": "新月",
                "layer": "layers/sky_4.png"
              },
              {
                "text": "满天星星",
                "elem": "星斗",
                "layer": "layers/sky_5.png"
              },
              {
                "text": "几朵云，慢慢漂过去",
                "elem": "流云",
                "layer": "layers/sky_2.png"
              }
            ]
          },
          {
            "q": "湖说，它可以替你保管一样东西。你会交给它什么？",
            "audio": "audio/v47.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "一个没人知道的愿望",
                "elem": null,
                "layer": null
              },
              {
                "text": "一句一直没说出口的话",
                "elem": null,
                "layer": null
              },
              {
                "text": "一段放不下的记忆",
                "elem": null,
                "layer": null
              },
              {
                "text": "不用了，我想自己带着",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "什么轻轻来到了你身边？",
            "audio": "audio/v48.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "一只红蜻蜓，停在你的指尖",
                "elem": "红蜻蜓",
                "layer": "layers/creature_1.png"
              },
              {
                "text": "一只鹤，落在不远处的浅滩",
                "elem": "鹤",
                "layer": "layers/creature_5.png"
              },
              {
                "text": "两尾鱼，游到了岸边",
                "elem": "游鱼",
                "layer": "layers/creature_4.png"
              },
              {
                "text": "几点萤火，绕着你飞",
                "elem": "萤火",
                "layer": "layers/creature_6.png"
              }
            ]
          },
          {
            "q": "起身前，你最后看了一眼：",
            "audio": "audio/v49.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "湖心一叶小舟，渔人正在收线",
                "elem": "小舟",
                "layer": "layers/ground_2.png"
              },
              {
                "text": "水面的涟漪，和远处的山",
                "elem": "涟漪",
                "layer": "layers/ground_5.png"
              },
              {
                "text": "湖上的小桥，有人慢慢走过",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              },
              {
                "text": "湖心的小亭，有人坐着，一动不动",
                "elem": "小亭",
                "layer": "layers/ground_1.png"
              }
            ]
          }
        ]
      },
      {
        "title": "心事",
        "intro": "你心里有一件事，说大不大，却一直放不下。今天，你带着它，走进了山里。",
        "introAudio": "audio/v50.mp3",
        "questions": [
          {
            "q": "山路边，什么吸引了你？",
            "audio": "audio/v51.mp3",
            "draw": "plant",
            "key": false,
            "options": [
              {
                "text": "一丛兰，长在石缝里，开得很安静",
                "elem": "兰",
                "layer": "layers/plant_1.png"
              },
              {
                "text": "一棵老松，被风吹斜了，还站着",
                "elem": "松",
                "layer": "layers/plant_5.png"
              },
              {
                "text": "一枝梅，在最冷的地方开了",
                "elem": "梅",
                "layer": "layers/plant_2.png"
              },
              {
                "text": "一片竹林，风过去以后，又静了",
                "elem": "竹",
                "layer": "layers/plant_0.png"
              }
            ]
          },
          {
            "q": "走着走着，那件心事又冒了出来。你会怎么对待它？",
            "audio": "audio/v52.mp3",
            "draw": null,
            "key": true,
            "options": [
              {
                "text": "先收起来，等一个人的时候再想",
                "elem": null,
                "layer": null
              },
              {
                "text": "想想身边的人，为了他们也得把它解决",
                "elem": null,
                "layer": null
              },
              {
                "text": "想找一个人说一说，哪怕只是听",
                "elem": null,
                "layer": null
              },
              {
                "text": "让它跟着走吧，不急着赶走它",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "你抬头，看见山顶的天：",
            "audio": "audio/v53.mp3",
            "draw": "sky",
            "key": false,
            "options": [
              {
                "text": "云从山腰慢慢漫过去",
                "elem": "流云",
                "layer": "layers/sky_2.png"
              },
              {
                "text": "下起了细雨",
                "elem": "细雨",
                "layer": "layers/sky_6.png"
              },
              {
                "text": "雨停了，挂起一道彩虹",
                "elem": "虹",
                "layer": "layers/sky_7.png"
              },
              {
                "text": "太阳快落山了",
                "elem": "夕阳",
                "layer": "layers/sky_0.png"
              }
            ]
          },
          {
            "q": "山顶有一间小屋，门口写着：「心事可以放在这里。」你会？",
            "audio": "audio/v54.mp3",
            "draw": null,
            "key": false,
            "options": [
              {
                "text": "放下它，但记住它的样子",
                "elem": null,
                "layer": null
              },
              {
                "text": "放下一半，留一半自己带着",
                "elem": null,
                "layer": null
              },
              {
                "text": "在门口坐一会儿，还不想放",
                "elem": null,
                "layer": null
              },
              {
                "text": "推门进去看看，里面还有谁的心事",
                "elem": null,
                "layer": null
              }
            ]
          },
          {
            "q": "下山的路上，你在哪里停了一会儿？",
            "audio": "audio/v55.mp3",
            "draw": "ground",
            "key": false,
            "options": [
              {
                "text": "一间茅屋前，炊烟刚刚升起",
                "elem": "茅屋",
                "layer": "layers/ground_8.png"
              },
              {
                "text": "溪边一块大石头上",
                "elem": "石",
                "layer": "layers/ground_0.png"
              },
              {
                "text": "山腰的小亭，回头看来时的路",
                "elem": "小亭",
                "layer": "layers/ground_1.png"
              },
              {
                "text": "一座小桥上，听水从脚下流过",
                "elem": "小桥",
                "layer": "layers/ground_6.png"
              }
            ]
          },
          {
            "q": "山脚下，谁在那里等你？",
            "audio": "audio/v56.mp3",
            "draw": "creature",
            "key": false,
            "options": [
              {
                "text": "一行归鸟，正往山里飞",
                "elem": "归鸟",
                "layer": "layers/creature_3.png"
              },
              {
                "text": "一只燕子，在屋檐下探头",
                "elem": "燕子",
                "layer": "layers/creature_0.png"
              },
              {
                "text": "一只鹤，站在溪边",
                "elem": "鹤",
                "layer": "layers/creature_5.png"
              },
              {
                "text": "几点萤火，亮在草丛里",
                "elem": "萤火",
                "layer": "layers/creature_6.png"
              }
            ]
          }
        ]
      }
    ]
  },
  "SEAL_INFO": [
    {
      "id": "qingyun",
      "name": "青云直上",
      "wish": "愿你走向心里想去的高处",
      "who": "给不肯将就、愿意选难走的路的人",
      "file": "seals/qingyun.png"
    },
    {
      "id": "kaijuan",
      "name": "开卷",
      "wish": "愿你在字里行间遇见自己",
      "who": "给爱想、爱把心事写下来的人",
      "file": "seals/kaijuan.png"
    },
    {
      "id": "houde",
      "name": "厚德载物",
      "wish": "愿你接住别人时也被好好接住",
      "who": "给总先替别人着想、把责任扛在肩上的人",
      "file": "seals/houde.png"
    },
    {
      "id": "cangqiao",
      "name": "藏巧于拙",
      "wish": "愿你的安静也被看见",
      "who": "给习惯把心事和本事都收得很深的人",
      "file": "seals/cangqiao.png"
    },
    {
      "id": "suiyuan",
      "name": "随缘",
      "wish": "愿你松手的时候一身轻",
      "who": "给懂得允许自己停下、顺其自然的人",
      "file": "seals/suiyuan.png"
    },
    {
      "id": "xile",
      "name": "喜乐",
      "wish": "愿你的笑也照亮自己",
      "who": "给渴望与人靠近、总把温暖带给别人的人",
      "file": "seals/xile.png"
    },
    {
      "id": "ruyuan",
      "name": "如愿",
      "wish": "愿心里那个愿望慢慢靠近",
      "who": "给还在等待、仍然相信的人",
      "file": "seals/ruyuan.png"
    },
    {
      "id": "xuewu",
      "name": "学无止境",
      "wish": "愿你永远保有好奇与热忱",
      "who": "给始终在路上的探索者与终身学习者",
      "file": "seals/xuewu.png"
    },
    {
      "id": "fu",
      "name": "福",
      "wish": "愿日常细微处皆有安稳福气",
      "who": "传统吉印，百搭每一张书签与诗笺",
      "file": "seals/fu.png"
    },
    {
      "id": "cai",
      "name": "财",
      "wish": "愿你的每一份耕耘皆有丰厚回响",
      "who": "给踏实前行、盼望顺遂丰盈的人",
      "file": "seals/cai.png"
    },
    {
      "id": "shou",
      "name": "寿",
      "wish": "愿岁月绵长，身心常安",
      "who": "赠自己，或送给珍重的长辈与亲友",
      "file": "seals/shou.png"
    },
    {
      "id": "fumao",
      "name": "福猫",
      "wish": "愿一份松弛与好运常伴左右",
      "who": "展台人气萌印，给需要轻松治愈的人",
      "file": "seals/fumao.png"
    }
  ],
  "NOTE_LIB": {
    "0": {
      "竹": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像被风吹弯又直起来的竹，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "风过寒篁影自斜",
          "心藏一节不言赊"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "兰": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像在石缝里安静开着的兰，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "石隙幽兰不自喧",
          "清香只在静中存"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "梅": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像在冷天里独自开着的梅，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "冷枝独自守寒霜",
          "未肯轻声诉短长"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "芦苇": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像随风弯下又站稳的芦苇，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "白苇随风低复起",
          "波心藏尽旧时声"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "柳": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像垂向水面、轻轻摆着的柳，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "垂丝点水不留痕",
          "独守长堤看暮云"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "松": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像在崖边站了很多年的松，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "崖上苍松风里立",
          "千重霜雪默然收"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "荷": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像根在泥里、花在水上的荷，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "碧水孤荷收露重",
          "深根不语自清凉"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "紫藤": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像一串一串垂下来的紫藤，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "紫穗垂帘遮旧院",
          "微风细雨静无言"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      },
      "菊": {
        "review": "有些重量，你习惯先收进心里，不轻易让人看出吃力。像在门前静静等着的菊，不声不响，却一直稳稳在那里。累的时候，不必总是自己撑着，停一停也没关系。",
        "poem": [
          "小院寒菊秋色静",
          "满怀心事自生香"
        ],
        "seal": "藏巧于拙",
        "rec": "愿你的安静也被看见"
      }
    },
    "1": {
      "竹": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。被风吹弯又直起来的竹，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "翠竿经雨仍撑伞",
          "留得清阴照晚霞"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "兰": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。在石缝里安静开着的兰，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "一叶孤兰承露重",
          "幽怀暗里护春温"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "梅": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。在冷天里独自开着的梅，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "寒梅先替春担雪",
          "一缕暗香暖旧廊"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "芦苇": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。随风弯下又站稳的芦苇，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "两岸寒芦遮晚渡",
          "孤舟犹载故人情"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "柳": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。垂向水面、轻轻摆着的柳，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "万缕青丝遮岸影",
          "微风拂过也生温"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "松": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。在崖边站了很多年的松，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "老干擎云遮远岫",
          "长林静护一山秋"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "荷": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。根在泥里、花在水上的荷，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "翠盖擎珠承骤雨",
          "花开水面照微光"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "紫藤": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。一串一串垂下来的紫藤，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "满架紫藤承暮露",
          "柔枝也护一庭暖"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      },
      "菊": {
        "review": "你总先留意身边人的需要，把重的那一份留给自己。在门前静静等着的菊，看似从容，其实也有撑得很累的时候；那些没说出口的辛苦，此刻有人看见了。",
        "poem": [
          "篱下黄花迎晚露",
          "霜寒犹自护秋光"
        ],
        "seal": "厚德载物",
        "rec": "愿你接住别人时也被好好接住"
      }
    },
    "2": {
      "竹": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像被风吹弯又直起来的竹，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "竹影轻敲窗外月",
          "有人共听夜风来"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "兰": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像在石缝里安静开着的兰，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "素瓣微开风里立",
          "遥知有客认清芬"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "梅": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像在冷天里独自开着的梅，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "雪里疏梅斜探月",
          "盼君驻足看微光"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "芦苇": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像随风弯下又站稳的芦苇，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "苇絮纷飞临水岸",
          "遥看灯火落潮生"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "柳": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像垂向水面、轻轻摆着的柳，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "柳色轻拂旧渡口",
          "春风替你候归人"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "松": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像在崖边站了很多年的松，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "松涛夜半无人语",
          "犹盼清风入客楼"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "荷": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像根在泥里、花在水上的荷，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "一池荷影摇清夜",
          "愿有知音共晚香"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "紫藤": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像一串一串垂下来的紫藤，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "藤花袅袅垂檐下",
          "静候归人话晚烟"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      },
      "菊": {
        "review": "表面上你走得很稳，心底其实留着一份等待，盼着有个人停下来听你说说话。像在门前静静等着的菊，安安静静地舒展着；愿你身边，常有懂你的人同行。",
        "poem": [
          "门前几簇秋菊暖",
          "只待归帆映夕阳"
        ],
        "seal": "喜乐",
        "rec": "愿你的笑也照亮自己"
      }
    },
    "3": {
      "竹": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像被风吹弯又直起来的竹，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "数竿疏竹随风俯",
          "心事松时叶自开"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "兰": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像在石缝里安静开着的兰，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "兰叶随风舒浅绿",
          "无须多语自芳菲"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "梅": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像在冷天里独自开着的梅，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "一树寒梅开自慢",
          "春风来日任清狂"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "芦苇": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像随风弯下又站稳的芦苇，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "风卷芦花轻似雪",
          "随波何必问归程"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "柳": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像垂向水面、轻轻摆着的柳，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "软柳依依随水漾",
          "心闲处处是清春"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "松": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像在崖边站了很多年的松，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "古松不计流年去",
          "卧看闲云过石洲"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "荷": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像根在泥里、花在水上的荷，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "水净荷开无俗念",
          "清风过处自安详"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "紫藤": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像一串一串垂下来的紫藤，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "一架藤花随日影",
          "闲看流水过窗前"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      },
      "菊": {
        "review": "你开始允许自己慢下来，不急着把每条路都算得清清楚楚。像在门前静静等着的菊，不争，也不赶，自有它的呼吸和节奏。这份难得的松弛，请好好留着。",
        "poem": [
          "篱菊不争春日艳",
          "秋风慢处最从容"
        ],
        "seal": "随缘",
        "rec": "愿你松手的时候一身轻"
      }
    }
  },
  "FINISH_AUDIO": "audio/v57.mp3",
  "CLOSING": "当然，你也可以在下方 12 枚实刻印章里，亲手挑一枚喜欢的盖上。",
  "CAT_ZH": {
    "sky": "天色",
    "plant": "植物",
    "creature": "小生灵",
    "ground": "地景"
  }
};
