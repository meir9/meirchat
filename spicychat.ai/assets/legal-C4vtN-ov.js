import{a as e,r as t}from"./rolldown-runtime-BWaJ3C7D.js";import{Fc as n,Vn as r,dc as i,qi as a,ra as o,sa as s,yr as c}from"./CheckoutV2-CIFwgT7P.js";import{Fn as l,Kn as u,Kt as d,Wn as f}from"./ChatDebugWidgetContent-DJ0tqYq_.js";import{Fi as p,Pi as m}from"./chat-DdKWeDyR.js";var h=/[\0-\x1F!-,\.\/:-@\[-\^`\{-\xA9\xAB-\xB4\xB6-\xB9\xBB-\xBF\xD7\xF7\u02C2-\u02C5\u02D2-\u02DF\u02E5-\u02EB\u02ED\u02EF-\u02FF\u0375\u0378\u0379\u037E\u0380-\u0385\u0387\u038B\u038D\u03A2\u03F6\u0482\u0530\u0557\u0558\u055A-\u055F\u0589-\u0590\u05BE\u05C0\u05C3\u05C6\u05C8-\u05CF\u05EB-\u05EE\u05F3-\u060F\u061B-\u061F\u066A-\u066D\u06D4\u06DD\u06DE\u06E9\u06FD\u06FE\u0700-\u070F\u074B\u074C\u07B2-\u07BF\u07F6-\u07F9\u07FB\u07FC\u07FE\u07FF\u082E-\u083F\u085C-\u085F\u086B-\u089F\u08B5\u08C8-\u08D2\u08E2\u0964\u0965\u0970\u0984\u098D\u098E\u0991\u0992\u09A9\u09B1\u09B3-\u09B5\u09BA\u09BB\u09C5\u09C6\u09C9\u09CA\u09CF-\u09D6\u09D8-\u09DB\u09DE\u09E4\u09E5\u09F2-\u09FB\u09FD\u09FF\u0A00\u0A04\u0A0B-\u0A0E\u0A11\u0A12\u0A29\u0A31\u0A34\u0A37\u0A3A\u0A3B\u0A3D\u0A43-\u0A46\u0A49\u0A4A\u0A4E-\u0A50\u0A52-\u0A58\u0A5D\u0A5F-\u0A65\u0A76-\u0A80\u0A84\u0A8E\u0A92\u0AA9\u0AB1\u0AB4\u0ABA\u0ABB\u0AC6\u0ACA\u0ACE\u0ACF\u0AD1-\u0ADF\u0AE4\u0AE5\u0AF0-\u0AF8\u0B00\u0B04\u0B0D\u0B0E\u0B11\u0B12\u0B29\u0B31\u0B34\u0B3A\u0B3B\u0B45\u0B46\u0B49\u0B4A\u0B4E-\u0B54\u0B58-\u0B5B\u0B5E\u0B64\u0B65\u0B70\u0B72-\u0B81\u0B84\u0B8B-\u0B8D\u0B91\u0B96-\u0B98\u0B9B\u0B9D\u0BA0-\u0BA2\u0BA5-\u0BA7\u0BAB-\u0BAD\u0BBA-\u0BBD\u0BC3-\u0BC5\u0BC9\u0BCE\u0BCF\u0BD1-\u0BD6\u0BD8-\u0BE5\u0BF0-\u0BFF\u0C0D\u0C11\u0C29\u0C3A-\u0C3C\u0C45\u0C49\u0C4E-\u0C54\u0C57\u0C5B-\u0C5F\u0C64\u0C65\u0C70-\u0C7F\u0C84\u0C8D\u0C91\u0CA9\u0CB4\u0CBA\u0CBB\u0CC5\u0CC9\u0CCE-\u0CD4\u0CD7-\u0CDD\u0CDF\u0CE4\u0CE5\u0CF0\u0CF3-\u0CFF\u0D0D\u0D11\u0D45\u0D49\u0D4F-\u0D53\u0D58-\u0D5E\u0D64\u0D65\u0D70-\u0D79\u0D80\u0D84\u0D97-\u0D99\u0DB2\u0DBC\u0DBE\u0DBF\u0DC7-\u0DC9\u0DCB-\u0DCE\u0DD5\u0DD7\u0DE0-\u0DE5\u0DF0\u0DF1\u0DF4-\u0E00\u0E3B-\u0E3F\u0E4F\u0E5A-\u0E80\u0E83\u0E85\u0E8B\u0EA4\u0EA6\u0EBE\u0EBF\u0EC5\u0EC7\u0ECE\u0ECF\u0EDA\u0EDB\u0EE0-\u0EFF\u0F01-\u0F17\u0F1A-\u0F1F\u0F2A-\u0F34\u0F36\u0F38\u0F3A-\u0F3D\u0F48\u0F6D-\u0F70\u0F85\u0F98\u0FBD-\u0FC5\u0FC7-\u0FFF\u104A-\u104F\u109E\u109F\u10C6\u10C8-\u10CC\u10CE\u10CF\u10FB\u1249\u124E\u124F\u1257\u1259\u125E\u125F\u1289\u128E\u128F\u12B1\u12B6\u12B7\u12BF\u12C1\u12C6\u12C7\u12D7\u1311\u1316\u1317\u135B\u135C\u1360-\u137F\u1390-\u139F\u13F6\u13F7\u13FE-\u1400\u166D\u166E\u1680\u169B-\u169F\u16EB-\u16ED\u16F9-\u16FF\u170D\u1715-\u171F\u1735-\u173F\u1754-\u175F\u176D\u1771\u1774-\u177F\u17D4-\u17D6\u17D8-\u17DB\u17DE\u17DF\u17EA-\u180A\u180E\u180F\u181A-\u181F\u1879-\u187F\u18AB-\u18AF\u18F6-\u18FF\u191F\u192C-\u192F\u193C-\u1945\u196E\u196F\u1975-\u197F\u19AC-\u19AF\u19CA-\u19CF\u19DA-\u19FF\u1A1C-\u1A1F\u1A5F\u1A7D\u1A7E\u1A8A-\u1A8F\u1A9A-\u1AA6\u1AA8-\u1AAF\u1AC1-\u1AFF\u1B4C-\u1B4F\u1B5A-\u1B6A\u1B74-\u1B7F\u1BF4-\u1BFF\u1C38-\u1C3F\u1C4A-\u1C4C\u1C7E\u1C7F\u1C89-\u1C8F\u1CBB\u1CBC\u1CC0-\u1CCF\u1CD3\u1CFB-\u1CFF\u1DFA\u1F16\u1F17\u1F1E\u1F1F\u1F46\u1F47\u1F4E\u1F4F\u1F58\u1F5A\u1F5C\u1F5E\u1F7E\u1F7F\u1FB5\u1FBD\u1FBF-\u1FC1\u1FC5\u1FCD-\u1FCF\u1FD4\u1FD5\u1FDC-\u1FDF\u1FED-\u1FF1\u1FF5\u1FFD-\u203E\u2041-\u2053\u2055-\u2070\u2072-\u207E\u2080-\u208F\u209D-\u20CF\u20F1-\u2101\u2103-\u2106\u2108\u2109\u2114\u2116-\u2118\u211E-\u2123\u2125\u2127\u2129\u212E\u213A\u213B\u2140-\u2144\u214A-\u214D\u214F-\u215F\u2189-\u24B5\u24EA-\u2BFF\u2C2F\u2C5F\u2CE5-\u2CEA\u2CF4-\u2CFF\u2D26\u2D28-\u2D2C\u2D2E\u2D2F\u2D68-\u2D6E\u2D70-\u2D7E\u2D97-\u2D9F\u2DA7\u2DAF\u2DB7\u2DBF\u2DC7\u2DCF\u2DD7\u2DDF\u2E00-\u2E2E\u2E30-\u3004\u3008-\u3020\u3030\u3036\u3037\u303D-\u3040\u3097\u3098\u309B\u309C\u30A0\u30FB\u3100-\u3104\u3130\u318F-\u319F\u31C0-\u31EF\u3200-\u33FF\u4DC0-\u4DFF\u9FFD-\u9FFF\uA48D-\uA4CF\uA4FE\uA4FF\uA60D-\uA60F\uA62C-\uA63F\uA673\uA67E\uA6F2-\uA716\uA720\uA721\uA789\uA78A\uA7C0\uA7C1\uA7CB-\uA7F4\uA828-\uA82B\uA82D-\uA83F\uA874-\uA87F\uA8C6-\uA8CF\uA8DA-\uA8DF\uA8F8-\uA8FA\uA8FC\uA92E\uA92F\uA954-\uA95F\uA97D-\uA97F\uA9C1-\uA9CE\uA9DA-\uA9DF\uA9FF\uAA37-\uAA3F\uAA4E\uAA4F\uAA5A-\uAA5F\uAA77-\uAA79\uAAC3-\uAADA\uAADE\uAADF\uAAF0\uAAF1\uAAF7-\uAB00\uAB07\uAB08\uAB0F\uAB10\uAB17-\uAB1F\uAB27\uAB2F\uAB5B\uAB6A-\uAB6F\uABEB\uABEE\uABEF\uABFA-\uABFF\uD7A4-\uD7AF\uD7C7-\uD7CA\uD7FC-\uD7FF\uE000-\uF8FF\uFA6E\uFA6F\uFADA-\uFAFF\uFB07-\uFB12\uFB18-\uFB1C\uFB29\uFB37\uFB3D\uFB3F\uFB42\uFB45\uFBB2-\uFBD2\uFD3E-\uFD4F\uFD90\uFD91\uFDC8-\uFDEF\uFDFC-\uFDFF\uFE10-\uFE1F\uFE30-\uFE32\uFE35-\uFE4C\uFE50-\uFE6F\uFE75\uFEFD-\uFF0F\uFF1A-\uFF20\uFF3B-\uFF3E\uFF40\uFF5B-\uFF65\uFFBF-\uFFC1\uFFC8\uFFC9\uFFD0\uFFD1\uFFD8\uFFD9\uFFDD-\uFFFF]|\uD800[\uDC0C\uDC27\uDC3B\uDC3E\uDC4E\uDC4F\uDC5E-\uDC7F\uDCFB-\uDD3F\uDD75-\uDDFC\uDDFE-\uDE7F\uDE9D-\uDE9F\uDED1-\uDEDF\uDEE1-\uDEFF\uDF20-\uDF2C\uDF4B-\uDF4F\uDF7B-\uDF7F\uDF9E\uDF9F\uDFC4-\uDFC7\uDFD0\uDFD6-\uDFFF]|\uD801[\uDC9E\uDC9F\uDCAA-\uDCAF\uDCD4-\uDCD7\uDCFC-\uDCFF\uDD28-\uDD2F\uDD64-\uDDFF\uDF37-\uDF3F\uDF56-\uDF5F\uDF68-\uDFFF]|\uD802[\uDC06\uDC07\uDC09\uDC36\uDC39-\uDC3B\uDC3D\uDC3E\uDC56-\uDC5F\uDC77-\uDC7F\uDC9F-\uDCDF\uDCF3\uDCF6-\uDCFF\uDD16-\uDD1F\uDD3A-\uDD7F\uDDB8-\uDDBD\uDDC0-\uDDFF\uDE04\uDE07-\uDE0B\uDE14\uDE18\uDE36\uDE37\uDE3B-\uDE3E\uDE40-\uDE5F\uDE7D-\uDE7F\uDE9D-\uDEBF\uDEC8\uDEE7-\uDEFF\uDF36-\uDF3F\uDF56-\uDF5F\uDF73-\uDF7F\uDF92-\uDFFF]|\uD803[\uDC49-\uDC7F\uDCB3-\uDCBF\uDCF3-\uDCFF\uDD28-\uDD2F\uDD3A-\uDE7F\uDEAA\uDEAD-\uDEAF\uDEB2-\uDEFF\uDF1D-\uDF26\uDF28-\uDF2F\uDF51-\uDFAF\uDFC5-\uDFDF\uDFF7-\uDFFF]|\uD804[\uDC47-\uDC65\uDC70-\uDC7E\uDCBB-\uDCCF\uDCE9-\uDCEF\uDCFA-\uDCFF\uDD35\uDD40-\uDD43\uDD48-\uDD4F\uDD74\uDD75\uDD77-\uDD7F\uDDC5-\uDDC8\uDDCD\uDDDB\uDDDD-\uDDFF\uDE12\uDE38-\uDE3D\uDE3F-\uDE7F\uDE87\uDE89\uDE8E\uDE9E\uDEA9-\uDEAF\uDEEB-\uDEEF\uDEFA-\uDEFF\uDF04\uDF0D\uDF0E\uDF11\uDF12\uDF29\uDF31\uDF34\uDF3A\uDF45\uDF46\uDF49\uDF4A\uDF4E\uDF4F\uDF51-\uDF56\uDF58-\uDF5C\uDF64\uDF65\uDF6D-\uDF6F\uDF75-\uDFFF]|\uD805[\uDC4B-\uDC4F\uDC5A-\uDC5D\uDC62-\uDC7F\uDCC6\uDCC8-\uDCCF\uDCDA-\uDD7F\uDDB6\uDDB7\uDDC1-\uDDD7\uDDDE-\uDDFF\uDE41-\uDE43\uDE45-\uDE4F\uDE5A-\uDE7F\uDEB9-\uDEBF\uDECA-\uDEFF\uDF1B\uDF1C\uDF2C-\uDF2F\uDF3A-\uDFFF]|\uD806[\uDC3B-\uDC9F\uDCEA-\uDCFE\uDD07\uDD08\uDD0A\uDD0B\uDD14\uDD17\uDD36\uDD39\uDD3A\uDD44-\uDD4F\uDD5A-\uDD9F\uDDA8\uDDA9\uDDD8\uDDD9\uDDE2\uDDE5-\uDDFF\uDE3F-\uDE46\uDE48-\uDE4F\uDE9A-\uDE9C\uDE9E-\uDEBF\uDEF9-\uDFFF]|\uD807[\uDC09\uDC37\uDC41-\uDC4F\uDC5A-\uDC71\uDC90\uDC91\uDCA8\uDCB7-\uDCFF\uDD07\uDD0A\uDD37-\uDD39\uDD3B\uDD3E\uDD48-\uDD4F\uDD5A-\uDD5F\uDD66\uDD69\uDD8F\uDD92\uDD99-\uDD9F\uDDAA-\uDEDF\uDEF7-\uDFAF\uDFB1-\uDFFF]|\uD808[\uDF9A-\uDFFF]|\uD809[\uDC6F-\uDC7F\uDD44-\uDFFF]|[\uD80A\uD80B\uD80E-\uD810\uD812-\uD819\uD824-\uD82B\uD82D\uD82E\uD830-\uD833\uD837\uD839\uD83D\uD83F\uD87B-\uD87D\uD87F\uD885-\uDB3F\uDB41-\uDBFF][\uDC00-\uDFFF]|\uD80D[\uDC2F-\uDFFF]|\uD811[\uDE47-\uDFFF]|\uD81A[\uDE39-\uDE3F\uDE5F\uDE6A-\uDECF\uDEEE\uDEEF\uDEF5-\uDEFF\uDF37-\uDF3F\uDF44-\uDF4F\uDF5A-\uDF62\uDF78-\uDF7C\uDF90-\uDFFF]|\uD81B[\uDC00-\uDE3F\uDE80-\uDEFF\uDF4B-\uDF4E\uDF88-\uDF8E\uDFA0-\uDFDF\uDFE2\uDFE5-\uDFEF\uDFF2-\uDFFF]|\uD821[\uDFF8-\uDFFF]|\uD823[\uDCD6-\uDCFF\uDD09-\uDFFF]|\uD82C[\uDD1F-\uDD4F\uDD53-\uDD63\uDD68-\uDD6F\uDEFC-\uDFFF]|\uD82F[\uDC6B-\uDC6F\uDC7D-\uDC7F\uDC89-\uDC8F\uDC9A-\uDC9C\uDC9F-\uDFFF]|\uD834[\uDC00-\uDD64\uDD6A-\uDD6C\uDD73-\uDD7A\uDD83\uDD84\uDD8C-\uDDA9\uDDAE-\uDE41\uDE45-\uDFFF]|\uD835[\uDC55\uDC9D\uDCA0\uDCA1\uDCA3\uDCA4\uDCA7\uDCA8\uDCAD\uDCBA\uDCBC\uDCC4\uDD06\uDD0B\uDD0C\uDD15\uDD1D\uDD3A\uDD3F\uDD45\uDD47-\uDD49\uDD51\uDEA6\uDEA7\uDEC1\uDEDB\uDEFB\uDF15\uDF35\uDF4F\uDF6F\uDF89\uDFA9\uDFC3\uDFCC\uDFCD]|\uD836[\uDC00-\uDDFF\uDE37-\uDE3A\uDE6D-\uDE74\uDE76-\uDE83\uDE85-\uDE9A\uDEA0\uDEB0-\uDFFF]|\uD838[\uDC07\uDC19\uDC1A\uDC22\uDC25\uDC2B-\uDCFF\uDD2D-\uDD2F\uDD3E\uDD3F\uDD4A-\uDD4D\uDD4F-\uDEBF\uDEFA-\uDFFF]|\uD83A[\uDCC5-\uDCCF\uDCD7-\uDCFF\uDD4C-\uDD4F\uDD5A-\uDFFF]|\uD83B[\uDC00-\uDDFF\uDE04\uDE20\uDE23\uDE25\uDE26\uDE28\uDE33\uDE38\uDE3A\uDE3C-\uDE41\uDE43-\uDE46\uDE48\uDE4A\uDE4C\uDE50\uDE53\uDE55\uDE56\uDE58\uDE5A\uDE5C\uDE5E\uDE60\uDE63\uDE65\uDE66\uDE6B\uDE73\uDE78\uDE7D\uDE7F\uDE8A\uDE9C-\uDEA0\uDEA4\uDEAA\uDEBC-\uDFFF]|\uD83C[\uDC00-\uDD2F\uDD4A-\uDD4F\uDD6A-\uDD6F\uDD8A-\uDFFF]|\uD83E[\uDC00-\uDFEF\uDFFA-\uDFFF]|\uD869[\uDEDE-\uDEFF]|\uD86D[\uDF35-\uDF3F]|\uD86E[\uDC1E\uDC1F]|\uD873[\uDEA2-\uDEAF]|\uD87A[\uDFE1-\uDFFF]|\uD87E[\uDE1E-\uDFFF]|\uD884[\uDF4B-\uDFFF]|\uDB40[\uDC00-\uDCFF\uDDF0-\uDFFF]/g,g=Object.hasOwnProperty,ee=class{constructor(){this.occurrences,this.reset()}slug(e,t){let n=this,r=te(e,t===!0),i=r;for(;g.call(n.occurrences,r);)n.occurrences[i]++,r=i+`-`+n.occurrences[i];return n.occurrences[r]=0,r}reset(){this.occurrences=Object.create(null)}};function te(e,t){return typeof e==`string`?(t||(e=e.toLowerCase()),e.replace(h,``).replace(/ /g,`-`)):``}function _(e){let t=e.type===`element`?e.tagName.toLowerCase():``,n=t.length===2&&t.charCodeAt(0)===104?t.charCodeAt(1):0;return n>48&&n<55?n-48:void 0}function v(e){return`children`in e?b(e):`value`in e?e.value:``}function y(e){return e.type===`text`?e.value:`children`in e?b(e):``}function b(e){let t=-1,n=[];for(;++t<e.children.length;)n[t]=y(e.children[t]);return n.join(``)}var x={},S=new ee;function C(e){let t=(e||x).prefix||``;return function(e){S.reset(),p(e,`element`,function(e){_(e)&&!e.properties.id&&(e.properties.id=t+S.slug(v(e)))})}}var w=e(u()),T=`# Complaint and Content Removal Policy

Last modified July 23, 2026

PixelChat.AI has a complaint process that allows You or anyone to report to PixelChat.AI any content or conduct that may be illegal or that otherwise violates our Terms & Conditions. To submit a complaint or request removal of content, please email support@pixelchat.ai with Your name, contact details, and a description of Your complaint or request. If You cannot contact PixelChat.AI by email, please write to PixelChat.AI at the address identified in our Terms & Conditions.

After receiving Your complaint, (a) PixelChat.AI will review and resolve all reported complaints within five (5) business days of submission; (b) where there is evidence that the reported content is illegal or otherwise non-compliant, including content that violates applicable credit card association standards, PixelChat.AI will remove that content immediately; (c) if PixelChat.AI requires further information or documents from You,PixelChat.AI will contact You to let You know; and (d) PixelChat.AI will in good faith take those actions as it considers appropriate to deal with the issue that Your complaint has raised. Except as set out below, PixelChat.AI is not required to inform You of the outcome of Your complaint.

## Content removal requests

Any person depicted in content on the Service may request removal of that content on the basis that they did not consent to being depicted. PixelChat.AI will notify that person of its decision on the request within five (5) business days of submission. If PixelChat.AI declines the request, that person may appeal by emailing support@pixelchat.ai with the subject line "Removal Appeal." The appeal will be reviewed by a member of the PixelChat.AI team who was not involved in the original decision, and PixelChat.AI will notify that person of its appeal decision within five (5) business days of submission.

## Independent review

If, after that appeal, the person who requested removal still disagrees with PixelChat.AI's decision, the disagreement will be resolved by an independent, neutral dispute-resolution body, whose decision will be binding. PixelChat.AI will bear the costs of that neutral dispute-resolution body for the review. This independent review applies only to a dispute related to a decision by PixelChat.AI to decline a request — made by a person depicted in the content (or their authorized representative) on the grounds that they did not consent to being depicted — to remove that content. It does not apply to any other complaint, report, or dispute, including: a report about content made by anyone who is not the person depicted in that content; a decision by PixelChat.AI to otherwise remove or restrict any content or account; or any billing or account matter. All such other disputes are governed by the section Agreement to Arbitrate in our Terms & Conditions.

You state that You will not make any complaint or request under this policy that is wholly unjustified, abusive, or made in bad faith. If PixelChat.AI determines that You have breached this warranty, PixelChat.AI may suspend or terminate Your account.`,E=`# Complaint and Content Removal Policy

Last modified July 23, 2026

SecretMate.AI has a complaint process that allows You or anyone to report to SecretMate.AI any content or conduct that may be illegal or that otherwise violates our Terms & Conditions. To submit a complaint or request removal of content, please email support@secretmate.ai with Your name, contact details, and a description of Your complaint or request. If You cannot contact SecretMate.AI by email, please write to SecretMate.AI at the address identified in our Terms & Conditions.

After receiving Your complaint, (a) SecretMate.AI will review and resolve all reported complaints within five (5) business days of submission; (b) where there is evidence that the reported content is illegal or otherwise non-compliant, including content that violates applicable credit card association standards, SecretMate.AI will remove that content immediately; (c) if SecretMate.AI requires further information or documents from You,SecretMate.AI will contact You to let You know; and (d) SecretMate.AI will in good faith take those actions as it considers appropriate to deal with the issue that Your complaint has raised. Except as set out below, SecretMate.AI is not required to inform You of the outcome of Your complaint.

## Content removal requests

Any person depicted in content on the Service may request removal of that content on the basis that they did not consent to being depicted. SecretMate.AI will notify that person of its decision on the request within five (5) business days of submission. If SecretMate.AI declines the request, that person may appeal by emailing support@secretmate.ai with the subject line "Removal Appeal." The appeal will be reviewed by a member of the SecretMate.AI team who was not involved in the original decision, and SecretMate.AI will notify that person of its appeal decision within five (5) business days of submission.

## Independent review

If, after that appeal, the person who requested removal still disagrees with SecretMate.AI's decision, the disagreement will be resolved by an independent, neutral dispute-resolution body, whose decision will be binding. SecretMate.AI will bear the costs of that neutral dispute-resolution body for the review. This independent review applies only to a dispute related to a decision by SecretMate.AI to decline a request — made by a person depicted in the content (or their authorized representative) on the grounds that they did not consent to being depicted — to remove that content. It does not apply to any other complaint, report, or dispute, including: a report about content made by anyone who is not the person depicted in that content; a decision by SecretMate.AI to otherwise remove or restrict any content or account; or any billing or account matter. All such other disputes are governed by the section Agreement to Arbitrate in our Terms & Conditions.

You state that You will not make any complaint or request under this policy that is wholly unjustified, abusive, or made in bad faith. If SecretMate.AI determines that You have breached this warranty, SecretMate.AI may suspend or terminate Your account.`,D=`# Complaint and Content Removal Policy

Last modified July 23, 2026

SpicyChat.AI has a complaint process that allows You or anyone to report to SpicyChat.AI any content or conduct that may be illegal or that otherwise violates our Terms & Conditions. To submit a complaint or request removal of content, please email support@spicychat.ai with Your name, contact details, and a description of Your complaint or request. If You cannot contact SpicyChat.AI by email, please write to SpicyChat.AI at the address identified in our Terms & Conditions.

After receiving Your complaint, (a) SpicyChat.AI will review and resolve all reported complaints within five (5) business days of submission; (b) where there is evidence that the reported content is illegal or otherwise non-compliant, including content that violates applicable credit card association standards, SpicyChat.AI will remove that content immediately; (c) if SpicyChat.AI requires further information or documents from You,SpicyChat.AI will contact You to let You know; and (d) SpicyChat.AI will in good faith take those actions as it considers appropriate to deal with the issue that Your complaint has raised. Except as set out below, SpicyChat.AI is not required to inform You of the outcome of Your complaint.

## Content removal requests

Any person depicted in content on the Service may request removal of that content on the basis that they did not consent to being depicted. SpicyChat.AI will notify that person of its decision on the request within five (5) business days of submission. If SpicyChat.AI declines the request, that person may appeal by emailing support@spicychat.ai with the subject line "Removal Appeal." The appeal will be reviewed by a member of the SpicyChat.AI team who was not involved in the original decision, and SpicyChat.AI will notify that person of its appeal decision within five (5) business days of submission.

## Independent review

If, after that appeal, the person who requested removal still disagrees with SpicyChat.AI's decision, the disagreement will be resolved by an independent, neutral dispute-resolution body, whose decision will be binding. SpicyChat.AI will bear the costs of that neutral dispute-resolution body for the review. This independent review applies **only** to a dispute related to a decision by SpicyChat.AI to decline a request — made by a person depicted in the content (or their authorized representative) on the grounds that they did not consent to being depicted — to remove that content. It does not apply to any other complaint, report, or dispute, including: a report about content made by anyone who is not the person depicted in that content; a decision by SpicyChat.AI to otherwise remove or restrict any content or account; or any billing or account matter. All such other disputes are governed by the section Agreement to Arbitrate in our Terms & Conditions.

You state that You will not make any complaint or request under this policy that is wholly unjustified, abusive, or made in bad faith. If SpicyChat.AI determines that You have breached this warranty, SpicyChat.AI may suspend or terminate Your account.`,O=t({default:()=>L}),k=f(),A={[l.PixelChat]:T,[l.SecretMate]:E,[l.SpicyChat]:D},j=e=>e.replaceAll(/\n/g,`  
`),M=e=>({id:t,children:n})=>{let r=t?(0,k.jsx)(`a`,{href:`#${t}`,className:`text-inherit no-underline`,"data-testid":`TermsPage-HeadingLink`,children:n}):n;return w.createElement(e,{id:t,className:`scroll-mt-24`},r)},N=[C],P={ul:({children:e})=>(0,k.jsx)(`ul`,{className:`m-3 ml-5`,children:e}),li:({children:e})=>(0,k.jsx)(`li`,{className:`mb-[0.625rem] leading-7 !list-disc `,children:e}),p:({children:e})=>(0,k.jsx)(`div`,{className:`mb-[20px] whitespace-pre-wrap leading-6`,children:e}),a:({children:e,href:t})=>(0,k.jsx)(i,{className:`text-link`,href:t??`#`,"aria-label":`important-link`,children:e}),h1:M(`h1`),h2:M(`h2`),h3:M(`h3`),h4:M(`h4`),h5:M(`h5`),h6:M(`h6`)},F=e=>{var t;let n=decodeURIComponent(e.replace(/^#/,``)).toLowerCase();n&&((t=document.getElementById(n))==null||t.scrollIntoView({behavior:`smooth`,block:`start`}))},I=({children:e})=>e?(0,k.jsx)(m,{rehypePlugins:N,components:P,children:j(e.trim())}):(0,k.jsx)(k.Fragment,{}),L=()=>{let e=d.applicationId,{hash:t,key:i}=n();return(0,w.useEffect)(()=>{if(!t)return;let e=window.requestAnimationFrame(()=>{F(t)});return()=>window.cancelAnimationFrame(e)},[t,i]),(0,k.jsxs)(`div`,{className:`contents`,"data-testid":`ComplaintPage`,children:[(0,k.jsx)(r,{pageId:`complaint`}),(0,k.jsx)(o,{children:(0,k.jsx)(s,{children:(0,k.jsx)(c,{})})}),(0,k.jsx)(I,{children:A[e]??``})]})},R=`# Privacy Policy

Last updated: Aug 14, 2024

This Privacy Policy describes Our policies and procedures on the collection, use and disclosure of Your information when You use the Service and tells You about Your privacy rights and how the law protects You.

We use Your Personal data to provide and improve the Service. By using the Service, You agree to the collection and use of information in accordance with this Privacy Policy.

## Interpretation and Definitions

### Interpretation

The words of which the initial letter is capitalized have meanings defined under the following conditions. The following definitions shall have the same meaning regardless of whether they appear in singular or in plural.

### Definitions

For the purposes of this Privacy Policy:

- **Account** means a unique account created for You to access our Service or parts of our Service.
- **Affiliate** means an entity that controls, is controlled by or is under common control with a party, where "control" means ownership of 50% or more of the shares, equity interest or other securities entitled to vote for election of directors or other managing authority.
- **Company** (referred to as either "the Company", "We", "Us" or "Our" in this Agreement) refers to PixelChat.AI, Corporate Address.
- **Cookies** are small files that are placed on Your computer, mobile device or any other device by a website, containing the details of Your browsing history on that website among its many uses.
- **Country** refers to: Canada
- **Device** means any device that can access the Service such as a computer, a cellphone or a digital tablet.
- **Personal Data** is any information that relates to an identified or identifiable individual.
- **Service** refers to the Website.
- **Service Provider** means any natural or legal person who processes the data on behalf of the Company. It refers to third-party companies or individuals employed by the Company to facilitate the Service, to provide the Service on behalf of the Company, to perform services related to the Service or to assist the Company in analyzing how the Service is used.
- **Third-party Social Media Service** refers to any website or any social network website through which a User can log in or create an account to use the Service.
- **Usage Data** refers to data collected automatically, either generated by the use of the Service or from the Service infrastructure itself (for example, the duration of a page visit).
- **Website** refers to PixelChat.AI, accessible from [https://www.pixelchat.ai](https://www.pixelchat.ai)
- **You** means the individual accessing or using the Service, or the company, or other legal entity on behalf of which such individual is accessing or using the Service, as applicable.

## Collecting and Using Your Personal Data

### Types of Data Collected

#### Personal Data

While using Our Service, We may ask You to provide Us with certain personally identifiable information that can be used to contact or identify You. Personally identifiable information may include, but is not limited to:

- Email address
- First name and last name
- Usage Data

#### Usage Data

Usage Data is collected automatically when using the Service.

Usage Data may include information such as Your Device's Internet Protocol address (e.g. IP address), browser type, browser version, the pages of our Service that You visit, the time and date of Your visit, the time spent on those pages, unique device identifiers and other diagnostic data.

When You access the Service by or through a mobile device, We may collect certain information automatically, including, but not limited to, the type of mobile device You use, Your mobile device unique ID, the IP address of Your mobile device, Your mobile operating system, the type of mobile Internet browser You use, unique device identifiers and other diagnostic data.

We may also collect information that Your browser sends whenever You visit our Service or when You access the Service by or through a mobile device.

#### Information from Third-Party Social Media Services

The Company allows You to create an account and log in to use the Service through the following Third-party Social Media Services:

- Google
- Discord
- Twitter
- LinkedIn

If You decide to register through or otherwise grant us access to a Third-Party Social Media Service, We may collect Personal data that is already associated with Your Third-Party Social Media Service's account, such as Your name or Your email address associated with that account.

You may also have the option of sharing additional information with the Company through Your Third-Party Social Media Service's account. If You choose to provide such information and Personal Data, during registration or otherwise, You are giving the Company permission to use, share, and store it in a manner consistent with this Privacy Policy.

#### Tracking Technologies and Cookies

We use Cookies and similar tracking technologies to track the activity on Our Service and store certain information. Tracking technologies used are beacons, tags, and scripts to collect and track information and to improve and analyze Our Service. The technologies We use may include:

- **Cookies or Browser Cookies.** A cookie is a small file placed on Your Device. You can instruct Your browser to refuse all Cookies or to indicate when a Cookie is being sent. However, if You do not accept Cookies, You may not be able to use some parts of our Service. Unless you have adjusted Your browser setting so that it will refuse Cookies, our Service may use Cookies.
- **Web Beacons.** Certain sections of our Service and our emails may contain small electronic files known as web beacons (also referred to as clear gifs, pixel tags, and single-pixel gifs) that permit the Company, for example, to count users who have visited those pages or opened an email and for other related website statistics (for example, recording the popularity of a certain section and verifying system and server integrity).

Cookies can be "Persistent" or "Session" Cookies. Persistent Cookies remain on Your personal computer or mobile device when You go offline, while Session Cookies are deleted as soon as You close Your web browser.

We use both Session and Persistent Cookies for the purposes set out below:

- **Necessary / Essential Cookies**
  Type: Session Cookies
  Purpose: These Cookies are essential to provide You with services available through the Website and to enable You to use some of its features. They help to authenticate users and prevent fraudulent use of user accounts. Without these Cookies, the services that You have asked for cannot be provided, and We only use these Cookies to provide You with those services.
- **Cookies Policy / Notice Acceptance Cookies**

  Type: Persistent Cookies
  Purpose: These Cookies identify if users have accepted the use of cookies on the Website.

- **Functionality Cookies**

  Type: Persistent Cookies
  Purpose: These Cookies allow us to remember choices You make when You use the Website, such as remembering your login details or language preference. The purpose of these Cookies is to provide You with a more personal experience and to avoid You having to re-enter your preferences every time You use the Website.

### Use of Your Personal Data

The Company may use Personal Data for the following purposes:

- **To provide and maintain our Service**, including to monitor the usage of our Service.
- **To manage Your Account:** to manage Your registration as a user of the Service. The Personal Data You provide can give You access to different functionalities of the Service that are available to You as a registered user.
- **To contact You:** To contact You by email, telephone calls, SMS, or other equivalent forms of electronic communication, such as a mobile application's push notifications regarding updates or informative communications related to the functionalities, products or contracted services, including the security updates, when necessary or reasonable for their implementation.
- **To provide You** with news, special offers and general information about other goods, services and events which we offer that are similar to those that you have already purchased or enquired about unless You have opted not to receive such information.
- **To manage Your requests:** To attend and manage Your requests to Us.

- **For business transfers:** We may use Your information to evaluate or conduct a merger, divestiture, restructuring, reorganization, dissolution, or other sale or transfer of some or all of Our assets, whether as a going concern or as part of bankruptcy, liquidation, or similar proceeding, in which Personal Data held by Us about our Service users is among the assets transferred.
- **For other purposes**: We may use Your information for other purposes, such as data analysis, identifying usage trends, determining the effectiveness of our promotional campaigns and to evaluate and improve our Service, products, services, marketing and your experience.

We may share Your personal information in the following situations:

- **With Service Providers:** We may share Your personal information with Service Providers to monitor and analyze the use of our Service, to contact You.
- **For business transfers:** We may share or transfer Your personal information in connection with, or during negotiations of, any merger, sale of Company assets, financing, or acquisition of all or a portion of Our business to another company.
- **With Affiliates:** We may share Your information with Our affiliates, in which case we will require those affiliates to honor this Privacy Policy. Affiliates include Our parent company and any other subsidiaries, joint venture partners or other companies that We control or that are under common control with Us.
- **With business partners:** We may share Your information with Our business partners to offer You certain products, services or promotions.
- **With other users:** when You share personal information or otherwise interact in the public areas with other users, such information may be viewed by all users and may be publicly distributed outside. If You interact with other users or register through a Third-Party Social Media Service, Your contacts on the Third-Party Social Media Service may see Your name, profile, pictures and description of Your activity. Similarly, other users will be able to view descriptions of Your activity, communicate with You and view Your profile.
- **With Your consent**: We may disclose Your personal information for any other purpose with Your consent.

### Retention of Your Personal Data

The Company will retain Your Personal Data only for as long as is necessary for the purposes set out in this Privacy Policy. We will retain and use Your Personal Data to the extent necessary to comply with our legal obligations (for example, if we are required to retain your data to comply with applicable laws), resolve disputes, and enforce our legal agreements and policies.

The Company will also retain Usage Data for internal analysis purposes. Usage Data is generally retained for a shorter period of time, except when this data is used to strengthen the security or to improve the functionality of Our Service, or We are legally obligated to retain this data for longer time periods.

### Transfer of Your Personal Data

Your information, including Personal Data, is processed at the Company's operating offices and in any other places where the parties involved in the processing are located. It means that this information may be transferred to — and maintained on — computers located outside of Your state, province, country or other governmental jurisdiction where the data protection laws may differ than those from Your jurisdiction.

Your consent to this Privacy Policy followed by Your submission of such information represents Your agreement to that transfer.

The Company will take all steps reasonably necessary to ensure that Your data is treated securely and in accordance with this Privacy Policy and no transfer of Your Personal Data will take place to an organization or a country unless there are adequate controls in place including the security of Your data and other personal information.

### Delete Your Personal Data

You have the right to delete or request that We assist in deleting the Personal Data that We have collected about You.

Our Service may give You the ability to delete certain information about You from within the Service.

You may update, amend, or delete Your information at any time by signing in to Your Account, if you have one, and visiting the account settings section that allows you to manage Your personal information. You may also contact Us to request access to, correct, or delete any personal information that You have provided to Us.

Please note, however, that We may need to retain certain information when we have a legal obligation or lawful basis to do so.

## Disclosure of Your Personal Data

### Business Transactions

If the Company is involved in a merger, acquisition or asset sale, Your Personal Data may be transferred. We will provide notice before Your Personal Data is transferred and becomes subject to a different Privacy Policy.

### Law enforcement

Under certain circumstances, the Company may be required to disclose Your Personal Data if required to do so by law or in response to valid requests by public authorities (e.g. a court or a government agency).

### Other legal requirements

The Company may disclose Your Personal Data in the good faith belief that such action is necessary to:

- Comply with a legal obligation
- Protect and defend the rights or property of the Company
- Prevent or investigate possible wrongdoing in connection with the Service
- Protect the personal safety of Users of the Service or the public
- Protect against legal liability

### Security of Your Personal Data

The security of Your Personal Data is important to Us, but remember that no method of transmission over the Internet, or method of electronic storage is 100% secure. While We strive to use commercially acceptable means to protect Your Personal Data, We cannot guarantee its absolute security.

## Children's Privacy

Our Service does not address anyone under the age of 18. We do not knowingly collect personally identifiable information from anyone under the age of 13. If You are a parent or guardian and You are aware that Your child has provided Us with Personal Data, please contact Us. If We become aware that We have collected Personal Data from anyone under the age of 13 without verification of parental consent, We take steps to remove that information from Our servers.

If We need to rely on consent as a legal basis for processing Your information and Your country requires consent from a parent, We may require Your parent's consent before We collect and use that information.

## Links to Other Websites

Our Service may contain links to other websites that are not operated by Us. If You click on a third party link, You will be directed to that third party's site. We strongly advise You to review the Privacy Policy of every site You visit.

We have no control over and assume no responsibility for the content, privacy policies or practices of any third party sites or services.

## Changes to this Privacy Policy

We may update Our Privacy Policy from time to time. We will notify You of any changes by posting the new Privacy Policy on this page.

We will let You know via email and/or a prominent notice on Our Service, prior to the change becoming effective and update the "Last updated" date at the top of this Privacy Policy.

You are advised to review this Privacy Policy periodically for any changes. Changes to this Privacy Policy are effective when they are posted on this page.

## Contact Us

If you have any questions about this Privacy Policy, You can contact us:

- By email: support@pixelchat.ai
`,z=`# Privacy Policy

Last updated: Aug 14, 2024

This Privacy Policy describes Our policies and procedures on the collection, use and disclosure of Your information when You use the Service and tells You about Your privacy rights and how the law protects You.

We use Your Personal data to provide and improve the Service. By using the Service, You agree to the collection and use of information in accordance with this Privacy Policy.

## Interpretation and Definitions

### Interpretation

The words of which the initial letter is capitalized have meanings defined under the following conditions. The following definitions shall have the same meaning regardless of whether they appear in singular or in plural.

### Definitions

For the purposes of this Privacy Policy:

- **Account** means a unique account created for You to access our Service or parts of our Service.
- **Affiliate** means an entity that controls, is controlled by or is under common control with a party, where "control" means ownership of 50% or more of the shares, equity interest or other securities entitled to vote for election of directors or other managing authority.
- **Company** (referred to as either "the Company", "We", "Us" or "Our" in this Agreement) refers to SecretMate.AI, Corporate Address.
- **Cookies** are small files that are placed on Your computer, mobile device or any other device by a website, containing the details of Your browsing history on that website among its many uses.
- **Country** refers to: Canada
- **Device** means any device that can access the Service such as a computer, a cellphone or a digital tablet.
- **Personal Data** is any information that relates to an identified or identifiable individual.
- **Service** refers to the Website.
- **Service Provider** means any natural or legal person who processes the data on behalf of the Company. It refers to third-party companies or individuals employed by the Company to facilitate the Service, to provide the Service on behalf of the Company, to perform services related to the Service or to assist the Company in analyzing how the Service is used.
- **Third-party Social Media Service** refers to any website or any social network website through which a User can log in or create an account to use the Service.
- **Usage Data** refers to data collected automatically, either generated by the use of the Service or from the Service infrastructure itself (for example, the duration of a page visit).
- **Website** refers to SecretMate.AI, accessible from [https://www.secretmate.ai](https://www.secretmate.ai)
- **You** means the individual accessing or using the Service, or the company, or other legal entity on behalf of which such individual is accessing or using the Service, as applicable.

## Collecting and Using Your Personal Data

### Types of Data Collected

#### Personal Data

While using Our Service, We may ask You to provide Us with certain personally identifiable information that can be used to contact or identify You. Personally identifiable information may include, but is not limited to:

- Email address
- First name and last name
- Usage Data

#### Usage Data

Usage Data is collected automatically when using the Service.

Usage Data may include information such as Your Device's Internet Protocol address (e.g. IP address), browser type, browser version, the pages of our Service that You visit, the time and date of Your visit, the time spent on those pages, unique device identifiers and other diagnostic data.

When You access the Service by or through a mobile device, We may collect certain information automatically, including, but not limited to, the type of mobile device You use, Your mobile device unique ID, the IP address of Your mobile device, Your mobile operating system, the type of mobile Internet browser You use, unique device identifiers and other diagnostic data.

We may also collect information that Your browser sends whenever You visit our Service or when You access the Service by or through a mobile device.

#### Information from Third-Party Social Media Services

The Company allows You to create an account and log in to use the Service through the following Third-party Social Media Services:

- Google
- Discord
- Twitter
- LinkedIn

If You decide to register through or otherwise grant us access to a Third-Party Social Media Service, We may collect Personal data that is already associated with Your Third-Party Social Media Service's account, such as Your name or Your email address associated with that account.

You may also have the option of sharing additional information with the Company through Your Third-Party Social Media Service's account. If You choose to provide such information and Personal Data, during registration or otherwise, You are giving the Company permission to use, share, and store it in a manner consistent with this Privacy Policy.

#### Tracking Technologies and Cookies

We use Cookies and similar tracking technologies to track the activity on Our Service and store certain information. Tracking technologies used are beacons, tags, and scripts to collect and track information and to improve and analyze Our Service. The technologies We use may include:

- **Cookies or Browser Cookies.** A cookie is a small file placed on Your Device. You can instruct Your browser to refuse all Cookies or to indicate when a Cookie is being sent. However, if You do not accept Cookies, You may not be able to use some parts of our Service. Unless you have adjusted Your browser setting so that it will refuse Cookies, our Service may use Cookies.
- **Web Beacons.** Certain sections of our Service and our emails may contain small electronic files known as web beacons (also referred to as clear gifs, pixel tags, and single-pixel gifs) that permit the Company, for example, to count users who have visited those pages or opened an email and for other related website statistics (for example, recording the popularity of a certain section and verifying system and server integrity).

Cookies can be "Persistent" or "Session" Cookies. Persistent Cookies remain on Your personal computer or mobile device when You go offline, while Session Cookies are deleted as soon as You close Your web browser.

We use both Session and Persistent Cookies for the purposes set out below:

- **Necessary / Essential Cookies**
  Type: Session Cookies
  Purpose: These Cookies are essential to provide You with services available through the Website and to enable You to use some of its features. They help to authenticate users and prevent fraudulent use of user accounts. Without these Cookies, the services that You have asked for cannot be provided, and We only use these Cookies to provide You with those services.
- **Cookies Policy / Notice Acceptance Cookies**

  Type: Persistent Cookies
  Purpose: These Cookies identify if users have accepted the use of cookies on the Website.

- **Functionality Cookies**

  Type: Persistent Cookies
  Purpose: These Cookies allow us to remember choices You make when You use the Website, such as remembering your login details or language preference. The purpose of these Cookies is to provide You with a more personal experience and to avoid You having to re-enter your preferences every time You use the Website.

### Use of Your Personal Data

The Company may use Personal Data for the following purposes:

- **To provide and maintain our Service**, including to monitor the usage of our Service.
- **To manage Your Account:** to manage Your registration as a user of the Service. The Personal Data You provide can give You access to different functionalities of the Service that are available to You as a registered user.
- **To contact You:** To contact You by email, telephone calls, SMS, or other equivalent forms of electronic communication, such as a mobile application's push notifications regarding updates or informative communications related to the functionalities, products or contracted services, including the security updates, when necessary or reasonable for their implementation.
- **To provide You** with news, special offers and general information about other goods, services and events which we offer that are similar to those that you have already purchased or enquired about unless You have opted not to receive such information.
- **To manage Your requests:** To attend and manage Your requests to Us.

- **For business transfers:** We may use Your information to evaluate or conduct a merger, divestiture, restructuring, reorganization, dissolution, or other sale or transfer of some or all of Our assets, whether as a going concern or as part of bankruptcy, liquidation, or similar proceeding, in which Personal Data held by Us about our Service users is among the assets transferred.
- **For other purposes**: We may use Your information for other purposes, such as data analysis, identifying usage trends, determining the effectiveness of our promotional campaigns and to evaluate and improve our Service, products, services, marketing and your experience.

We may share Your personal information in the following situations:

- **With Service Providers:** We may share Your personal information with Service Providers to monitor and analyze the use of our Service, to contact You.
- **For business transfers:** We may share or transfer Your personal information in connection with, or during negotiations of, any merger, sale of Company assets, financing, or acquisition of all or a portion of Our business to another company.
- **With Affiliates:** We may share Your information with Our affiliates, in which case we will require those affiliates to honor this Privacy Policy. Affiliates include Our parent company and any other subsidiaries, joint venture partners or other companies that We control or that are under common control with Us.
- **With business partners:** We may share Your information with Our business partners to offer You certain products, services or promotions.
- **With other users:** when You share personal information or otherwise interact in the public areas with other users, such information may be viewed by all users and may be publicly distributed outside. If You interact with other users or register through a Third-Party Social Media Service, Your contacts on the Third-Party Social Media Service may see Your name, profile, pictures and description of Your activity. Similarly, other users will be able to view descriptions of Your activity, communicate with You and view Your profile.
- **With Your consent**: We may disclose Your personal information for any other purpose with Your consent.

### Retention of Your Personal Data

The Company will retain Your Personal Data only for as long as is necessary for the purposes set out in this Privacy Policy. We will retain and use Your Personal Data to the extent necessary to comply with our legal obligations (for example, if we are required to retain your data to comply with applicable laws), resolve disputes, and enforce our legal agreements and policies.

The Company will also retain Usage Data for internal analysis purposes. Usage Data is generally retained for a shorter period of time, except when this data is used to strengthen the security or to improve the functionality of Our Service, or We are legally obligated to retain this data for longer time periods.

### Transfer of Your Personal Data

Your information, including Personal Data, is processed at the Company's operating offices and in any other places where the parties involved in the processing are located. It means that this information may be transferred to — and maintained on — computers located outside of Your state, province, country or other governmental jurisdiction where the data protection laws may differ than those from Your jurisdiction.

Your consent to this Privacy Policy followed by Your submission of such information represents Your agreement to that transfer.

The Company will take all steps reasonably necessary to ensure that Your data is treated securely and in accordance with this Privacy Policy and no transfer of Your Personal Data will take place to an organization or a country unless there are adequate controls in place including the security of Your data and other personal information.

### Delete Your Personal Data

You have the right to delete or request that We assist in deleting the Personal Data that We have collected about You.

Our Service may give You the ability to delete certain information about You from within the Service.

You may update, amend, or delete Your information at any time by signing in to Your Account, if you have one, and visiting the account settings section that allows you to manage Your personal information. You may also contact Us to request access to, correct, or delete any personal information that You have provided to Us.

Please note, however, that We may need to retain certain information when we have a legal obligation or lawful basis to do so.

## Disclosure of Your Personal Data

### Business Transactions

If the Company is involved in a merger, acquisition or asset sale, Your Personal Data may be transferred. We will provide notice before Your Personal Data is transferred and becomes subject to a different Privacy Policy.

### Law enforcement

Under certain circumstances, the Company may be required to disclose Your Personal Data if required to do so by law or in response to valid requests by public authorities (e.g. a court or a government agency).

### Other legal requirements

The Company may disclose Your Personal Data in the good faith belief that such action is necessary to:

- Comply with a legal obligation
- Protect and defend the rights or property of the Company
- Prevent or investigate possible wrongdoing in connection with the Service
- Protect the personal safety of Users of the Service or the public
- Protect against legal liability

### Security of Your Personal Data

The security of Your Personal Data is important to Us, but remember that no method of transmission over the Internet, or method of electronic storage is 100% secure. While We strive to use commercially acceptable means to protect Your Personal Data, We cannot guarantee its absolute security.

## Children's Privacy

Our Service does not address anyone under the age of 18. We do not knowingly collect personally identifiable information from anyone under the age of 13. If You are a parent or guardian and You are aware that Your child has provided Us with Personal Data, please contact Us. If We become aware that We have collected Personal Data from anyone under the age of 13 without verification of parental consent, We take steps to remove that information from Our servers.

If We need to rely on consent as a legal basis for processing Your information and Your country requires consent from a parent, We may require Your parent's consent before We collect and use that information.

## Links to Other Websites

Our Service may contain links to other websites that are not operated by Us. If You click on a third party link, You will be directed to that third party's site. We strongly advise You to review the Privacy Policy of every site You visit.

We have no control over and assume no responsibility for the content, privacy policies or practices of any third party sites or services.

## Changes to this Privacy Policy

We may update Our Privacy Policy from time to time. We will notify You of any changes by posting the new Privacy Policy on this page.

We will let You know via email and/or a prominent notice on Our Service, prior to the change becoming effective and update the "Last updated" date at the top of this Privacy Policy.

You are advised to review this Privacy Policy periodically for any changes. Changes to this Privacy Policy are effective when they are posted on this page.

## Contact Us

If you have any questions about this Privacy Policy, You can contact us:

- By email: support@secretmate.ai
`,B=`# Privacy Policy

Last updated: May 04, 2023

This Privacy Policy describes Our policies and procedures on the collection, use and disclosure of Your information when You use the Service and tells You about Your privacy rights and how the law protects You.

We use Your Personal data to provide and improve the Service. By using the Service, You agree to the collection and use of information in accordance with this Privacy Policy.

## Interpretation and Definitions

### Interpretation

The words of which the initial letter is capitalized have meanings defined under the following conditions. The following definitions shall have the same meaning regardless of whether they appear in singular or in plural.

### Definitions

For the purposes of this Privacy Policy:

- **Account** means a unique account created for You to access our Service or parts of our Service.
- **Affiliate** means an entity that controls, is controlled by or is under common control with a party, where "control" means ownership of 50% or more of the shares, equity interest or other securities entitled to vote for election of directors or other managing authority.
- **Company** (referred to as either "the Company", "We", "Us" or "Our" in this Agreement) refers to SpicyChat.AI, Corporate Address.
- **Cookies** are small files that are placed on Your computer, mobile device or any other device by a website, containing the details of Your browsing history on that website among its many uses.
- **Country** refers to: Canada
- **Device** means any device that can access the Service such as a computer, a cellphone or a digital tablet.
- **Personal Data** is any information that relates to an identified or identifiable individual.
- **Service** refers to the Website.
- **Service Provider** means any natural or legal person who processes the data on behalf of the Company. It refers to third-party companies or individuals employed by the Company to facilitate the Service, to provide the Service on behalf of the Company, to perform services related to the Service or to assist the Company in analyzing how the Service is used.
- **Third-party Social Media Service** refers to any website or any social network website through which a User can log in or create an account to use the Service.
- **Usage Data** refers to data collected automatically, either generated by the use of the Service or from the Service infrastructure itself (for example, the duration of a page visit).
- **Website** refers to SpicyChat.AI, accessible from [https://www.spicychat.ai](https://www.spicychat.ai)
- **You** means the individual accessing or using the Service, or the company, or other legal entity on behalf of which such individual is accessing or using the Service, as applicable.

## Collecting and Using Your Personal Data

### Types of Data Collected

#### Personal Data

While using Our Service, We may ask You to provide Us with certain personally identifiable information that can be used to contact or identify You. Personally identifiable information may include, but is not limited to:

- Email address
- First name and last name
- Usage Data

#### Usage Data

Usage Data is collected automatically when using the Service.

Usage Data may include information such as Your Device's Internet Protocol address (e.g. IP address), browser type, browser version, the pages of our Service that You visit, the time and date of Your visit, the time spent on those pages, unique device identifiers and other diagnostic data.

When You access the Service by or through a mobile device, We may collect certain information automatically, including, but not limited to, the type of mobile device You use, Your mobile device unique ID, the IP address of Your mobile device, Your mobile operating system, the type of mobile Internet browser You use, unique device identifiers and other diagnostic data.

We may also collect information that Your browser sends whenever You visit our Service or when You access the Service by or through a mobile device.

#### Information from Third-Party Social Media Services

The Company allows You to create an account and log in to use the Service through the following Third-party Social Media Services:

- Google
- Discord
- Twitter
- LinkedIn

If You decide to register through or otherwise grant us access to a Third-Party Social Media Service, We may collect Personal data that is already associated with Your Third-Party Social Media Service's account, such as Your name or Your email address associated with that account.

You may also have the option of sharing additional information with the Company through Your Third-Party Social Media Service's account. If You choose to provide such information and Personal Data, during registration or otherwise, You are giving the Company permission to use, share, and store it in a manner consistent with this Privacy Policy.

#### Tracking Technologies and Cookies

We use Cookies and similar tracking technologies to track the activity on Our Service and store certain information. Tracking technologies used are beacons, tags, and scripts to collect and track information and to improve and analyze Our Service. The technologies We use may include:

- **Cookies or Browser Cookies.** A cookie is a small file placed on Your Device. You can instruct Your browser to refuse all Cookies or to indicate when a Cookie is being sent. However, if You do not accept Cookies, You may not be able to use some parts of our Service. Unless you have adjusted Your browser setting so that it will refuse Cookies, our Service may use Cookies.
- **Web Beacons.** Certain sections of our Service and our emails may contain small electronic files known as web beacons (also referred to as clear gifs, pixel tags, and single-pixel gifs) that permit the Company, for example, to count users who have visited those pages or opened an email and for other related website statistics (for example, recording the popularity of a certain section and verifying system and server integrity).

Cookies can be "Persistent" or "Session" Cookies. Persistent Cookies remain on Your personal computer or mobile device when You go offline, while Session Cookies are deleted as soon as You close Your web browser.

We use both Session and Persistent Cookies for the purposes set out below:

- **Necessary / Essential Cookies**
  Type: Session Cookies
  Purpose: These Cookies are essential to provide You with services available through the Website and to enable You to use some of its features. They help to authenticate users and prevent fraudulent use of user accounts. Without these Cookies, the services that You have asked for cannot be provided, and We only use these Cookies to provide You with those services.
- **Cookies Policy / Notice Acceptance Cookies**

  Type: Persistent Cookies
  Purpose: These Cookies identify if users have accepted the use of cookies on the Website.

- **Functionality Cookies**

  Type: Persistent Cookies
  Purpose: These Cookies allow us to remember choices You make when You use the Website, such as remembering your login details or language preference. The purpose of these Cookies is to provide You with a more personal experience and to avoid You having to re-enter your preferences every time You use the Website.

### Use of Your Personal Data

The Company may use Personal Data for the following purposes:

- **To provide and maintain our Service**, including to monitor the usage of our Service.
- **To manage Your Account:** to manage Your registration as a user of the Service. The Personal Data You provide can give You access to different functionalities of the Service that are available to You as a registered user.
- **To contact You:** To contact You by email, telephone calls, SMS, or other equivalent forms of electronic communication, such as a mobile application's push notifications regarding updates or informative communications related to the functionalities, products or contracted services, including the security updates, when necessary or reasonable for their implementation.
- **To provide You** with news, special offers and general information about other goods, services and events which we offer that are similar to those that you have already purchased or enquired about unless You have opted not to receive such information.
- **To manage Your requests:** To attend and manage Your requests to Us.

- **For business transfers:** We may use Your information to evaluate or conduct a merger, divestiture, restructuring, reorganization, dissolution, or other sale or transfer of some or all of Our assets, whether as a going concern or as part of bankruptcy, liquidation, or similar proceeding, in which Personal Data held by Us about our Service users is among the assets transferred.
- **For other purposes**: We may use Your information for other purposes, such as data analysis, identifying usage trends, determining the effectiveness of our promotional campaigns and to evaluate and improve our Service, products, services, marketing and your experience.

We may share Your personal information in the following situations:

- **With Service Providers:** We may share Your personal information with Service Providers to monitor and analyze the use of our Service, to contact You.
- **For business transfers:** We may share or transfer Your personal information in connection with, or during negotiations of, any merger, sale of Company assets, financing, or acquisition of all or a portion of Our business to another company.
- **With Affiliates:** We may share Your information with Our affiliates, in which case we will require those affiliates to honor this Privacy Policy. Affiliates include Our parent company and any other subsidiaries, joint venture partners or other companies that We control or that are under common control with Us.
- **With business partners:** We may share Your information with Our business partners to offer You certain products, services or promotions.
- **With other users:** when You share personal information or otherwise interact in the public areas with other users, such information may be viewed by all users and may be publicly distributed outside. If You interact with other users or register through a Third-Party Social Media Service, Your contacts on the Third-Party Social Media Service may see Your name, profile, pictures and description of Your activity. Similarly, other users will be able to view descriptions of Your activity, communicate with You and view Your profile.
- **With Your consent**: We may disclose Your personal information for any other purpose with Your consent.

### Retention of Your Personal Data

The Company will retain Your Personal Data only for as long as is necessary for the purposes set out in this Privacy Policy. We will retain and use Your Personal Data to the extent necessary to comply with our legal obligations (for example, if we are required to retain your data to comply with applicable laws), resolve disputes, and enforce our legal agreements and policies.

The Company will also retain Usage Data for internal analysis purposes. Usage Data is generally retained for a shorter period of time, except when this data is used to strengthen the security or to improve the functionality of Our Service, or We are legally obligated to retain this data for longer time periods.

### Transfer of Your Personal Data

Your information, including Personal Data, is processed at the Company's operating offices and in any other places where the parties involved in the processing are located. It means that this information may be transferred to — and maintained on — computers located outside of Your state, province, country or other governmental jurisdiction where the data protection laws may differ than those from Your jurisdiction.

Your consent to this Privacy Policy followed by Your submission of such information represents Your agreement to that transfer.

The Company will take all steps reasonably necessary to ensure that Your data is treated securely and in accordance with this Privacy Policy and no transfer of Your Personal Data will take place to an organization or a country unless there are adequate controls in place including the security of Your data and other personal information.

### Delete Your Personal Data

You have the right to delete or request that We assist in deleting the Personal Data that We have collected about You.

Our Service may give You the ability to delete certain information about You from within the Service.

You may update, amend, or delete Your information at any time by signing in to Your Account, if you have one, and visiting the account settings section that allows you to manage Your personal information. You may also contact Us to request access to, correct, or delete any personal information that You have provided to Us.

Please note, however, that We may need to retain certain information when we have a legal obligation or lawful basis to do so.

## Disclosure of Your Personal Data

### Business Transactions

If the Company is involved in a merger, acquisition or asset sale, Your Personal Data may be transferred. We will provide notice before Your Personal Data is transferred and becomes subject to a different Privacy Policy.

### Law enforcement

Under certain circumstances, the Company may be required to disclose Your Personal Data if required to do so by law or in response to valid requests by public authorities (e.g. a court or a government agency).

### Other legal requirements

The Company may disclose Your Personal Data in the good faith belief that such action is necessary to:

- Comply with a legal obligation
- Protect and defend the rights or property of the Company
- Prevent or investigate possible wrongdoing in connection with the Service
- Protect the personal safety of Users of the Service or the public
- Protect against legal liability

### Security of Your Personal Data

The security of Your Personal Data is important to Us, but remember that no method of transmission over the Internet, or method of electronic storage is 100% secure. While We strive to use commercially acceptable means to protect Your Personal Data, We cannot guarantee its absolute security.

## Children's Privacy

Our Service does not address anyone under the age of 18. We do not knowingly collect personally identifiable information from anyone under the age of 13. If You are a parent or guardian and You are aware that Your child has provided Us with Personal Data, please contact Us. If We become aware that We have collected Personal Data from anyone under the age of 13 without verification of parental consent, We take steps to remove that information from Our servers.

If We need to rely on consent as a legal basis for processing Your information and Your country requires consent from a parent, We may require Your parent's consent before We collect and use that information.

## Links to Other Websites

Our Service may contain links to other websites that are not operated by Us. If You click on a third party link, You will be directed to that third party's site. We strongly advise You to review the Privacy Policy of every site You visit.

We have no control over and assume no responsibility for the content, privacy policies or practices of any third party sites or services.

## Changes to this Privacy Policy

We may update Our Privacy Policy from time to time. We will notify You of any changes by posting the new Privacy Policy on this page.

We will let You know via email and/or a prominent notice on Our Service, prior to the change becoming effective and update the "Last updated" date at the top of this Privacy Policy.

You are advised to review this Privacy Policy periodically for any changes. Changes to this Privacy Policy are effective when they are posted on this page.

## Contact Us

If you have any questions about this Privacy Policy, You can contact us:

- By email: support@spicychat.ai
`,V=t({default:()=>G}),H={[l.PixelChat]:R,[l.SecretMate]:z,[l.SpicyChat]:B},U=e=>e.replaceAll(/\n/g,`  
`),W={ul:({children:e})=>(0,k.jsx)(`ul`,{className:`m-3 ml-5`,children:e}),li:({children:e})=>(0,k.jsx)(`li`,{className:`mb-[0.625rem] leading-7`,children:e}),p:({children:e})=>(0,k.jsx)(`div`,{className:`mb-[20px] whitespace-pre-wrap leading-6`,children:e}),a:({children:e,href:t})=>(0,k.jsx)(i,{className:`text-link`,href:t??`#`,"aria-label":`important-link`,children:e})},ne=({children:e})=>e?(0,k.jsx)(m,{components:W,children:U(e.trim())}):(0,k.jsx)(k.Fragment,{}),G=()=>{let e=d.applicationId;return(0,k.jsxs)(`div`,{className:`contents`,"data-testid":`PrivacyPage`,children:[(0,k.jsx)(r,{pageId:`privacy`}),(0,k.jsx)(o,{children:(0,k.jsx)(s,{children:(0,k.jsx)(c,{})})}),(0,k.jsx)(ne,{children:H[e]??``})]})},K=`# Refund Policy

Last updated: October 7th, 2026

Fees are non-refundable once the Login details have been used on Portal. Non-use of a Membership or inability of User to access the Website through no fault of PixelChat.AI shall not be grounds for a refund of Fees. Company does not provide refunds or credits for any partial-month Membership periods.

In the event a refund is issued, ALL refunds will be made by PixelChat.AI who will credit the Payment Method used to make the original purchase. NO refunds will be made by cash or paper check. ALL refunds will be issued within ten (10) days of communication between the User and the Company's Client Relations department.

In the event a product and/or service is listed at an incorrect price or with incorrect information due to typographical error, we shall have the right to refuse or cancel any orders placed for the product and/or service listed at the incorrect price. We shall have the right to refuse or cancel any such order whether or not the order has been confirmed and your credit card charged. If your credit card has already been charged for the purchase and your order is canceled, we shall immediately issue a credit to your credit card account or other payment account in the amount of the charge.

This refund policy does not apply when the payment method You used to purchase a membership does not offer the possibility to issue such a refund. This includes, but is not limited to, payment in cryptocurrency.

Refunds through some payment providers, including but not limited to Apple, are processed by the payment provider and PixelChat.AI doesn’t have complete control on the finality and therefore can’t guarantee how the refund will be issued.
`,q=`# Refund Policy

Last updated: October 7th, 2026

Fees are non-refundable once the Login details have been used on Portal. Non-use of a Membership or inability of User to access the Website through no fault of SecretMate.AI shall not be grounds for a refund of Fees. Company does not provide refunds or credits for any partial-month Membership periods.

In the event a refund is issued, ALL refunds will be made by SecretMate.AI who will credit the Payment Method used to make the original purchase. NO refunds will be made by cash or paper check. ALL refunds will be issued within ten (10) days of communication between the User and the Company's Client Relations department.

In the event a product and/or service is listed at an incorrect price or with incorrect information due to typographical error, we shall have the right to refuse or cancel any orders placed for the product and/or service listed at the incorrect price. We shall have the right to refuse or cancel any such order whether or not the order has been confirmed and your credit card charged. If your credit card has already been charged for the purchase and your order is canceled, we shall immediately issue a credit to your credit card account or other payment account in the amount of the charge.

This refund policy does not apply when the payment method You used to purchase a membership does not offer the possibility to issue such a refund. This includes, but is not limited to, payment in cryptocurrency.

Refunds through some payment providers, including but not limited to Apple, are processed by the payment provider and SecretMate.AI doesn’t have complete control on the finality and therefore can’t guarantee how the refund will be issued.
`,J=`# Refund Policy

Last updated: October 7th, 2026

Fees are non-refundable once the Login details have been used on Portal. Non-use of a Membership or inability of User to access the Website through no fault of Spicychat.AI shall not be grounds for a refund of Fees. Company does not provide refunds or credits for any partial-month Membership periods.

In the event a refund is issued, ALL refunds will be made by SpicyChat.AI who will credit the Payment Method used to make the original purchase. NO refunds will be made by cash or paper check. ALL refunds will be issued within ten (10) days of communication between the User and the Company's Client Relations department.

In the event a product and/or service is listed at an incorrect price or with incorrect information due to typographical error, we shall have the right to refuse or cancel any orders placed for the product and/or service listed at the incorrect price. We shall have the right to refuse or cancel any such order whether or not the order has been confirmed and your credit card charged. If your credit card has already been charged for the purchase and your order is canceled, we shall immediately issue a credit to your credit card account or other payment account in the amount of the charge.

This refund policy does not apply when the payment method You used to purchase a membership does not offer the possibility to issue such a refund. This includes, but is not limited to, payment in cryptocurrency.

Refunds through some payment providers, including but not limited to Apple, are processed by the payment provider and SpicyChat.AI doesn’t have complete control on the finality and therefore can’t guarantee how the refund will be issued.
`,Y=t({default:()=>ae}),X={[l.PixelChat]:K,[l.SecretMate]:q,[l.SpicyChat]:J},Z=e=>e.replaceAll(/\n/g,`  
`),re={p:({children:e})=>(0,k.jsx)(`div`,{className:`mb-[20px] whitespace-pre-wrap leading-6`,children:e}),ul:({children:e})=>(0,k.jsx)(`ul`,{className:`m-3 ml-5`,children:e}),li:({children:e})=>(0,k.jsx)(`li`,{className:`mb-[0.625rem] leading-7`,children:e}),a:({children:e,href:t})=>(0,k.jsx)(i,{className:`text-link`,href:t??`#`,"aria-label":`important-link`,children:e})},ie=({children:e})=>e?(0,k.jsx)(m,{components:re,children:Z(e.trim())}):(0,k.jsx)(k.Fragment,{}),ae=()=>{let e=d.applicationId;return(0,k.jsxs)(`div`,{className:`contents`,"data-testid":`RefundPolicyPage`,children:[(0,k.jsx)(r,{pageId:`refundPolicy`}),(0,k.jsx)(o,{children:(0,k.jsx)(s,{children:(0,k.jsx)(c,{})})}),(0,k.jsx)(ie,{children:X[e]??``})]})},oe=`## 2257 Record-Keeping Requirements Compliance Statement

Last updated: Jan 10, 2024

All visual depictions displayed on this website, **SecretMate.AI**, are exempt from the provision of 18 U.S.C. §2257, 2257A and/or 28 C.F.R. 75 because:

1. They do not portray actual human beings engaged in actual sexually explicit conduct.
2. They are exclusively artificial creations generated by Artificial Intelligence (AI).
3. No human models, actors, actresses, or other persons appear in any of the generated images on this website.

**SecretMate.AI** is committed to only displaying AI-generated content that complies with all applicable laws and regulations. The AI-generated images on this website are created and provided with a strict adherence to ethical guidelines and do not involve the use or depiction of real humans.

For further inquiries or clarification regarding our compliance with 2257 regulations, please contact legal at nextday.ai .
`,se=`## 2257 Record-Keeping Requirements Compliance Statement

Last updated: Jan 10, 2024

All visual depictions displayed on this website, **SpicyChat.ai**, are exempt from the provision of 18 U.S.C. §2257, 2257A and/or 28 C.F.R. 75 because:

1. They do not portray actual human beings engaged in actual sexually explicit conduct.
2. They are exclusively artificial creations generated by Artificial Intelligence (AI).
3. No human models, actors, actresses, or other persons appear in any of the generated images on this website.

**SpicyChat.ai** is committed to only displaying AI-generated content that complies with all applicable laws and regulations. The AI-generated images on this website are created and provided with a strict adherence to ethical guidelines and do not involve the use or depiction of real humans.

For further inquiries or clarification regarding our compliance with 2257 regulations, please contact legal at nextday.ai .`,ce=t({default:()=>pe}),le={[l.SecretMate]:oe,[l.SpicyChat]:se},ue=e=>e.replaceAll(/\n/g,`  
`),de={p:({children:e})=>(0,k.jsx)(`div`,{className:`mb-5 whitespace-pre-wrap leading-6`,children:e}),li:({children:e})=>(0,k.jsx)(`li`,{className:`mb-2.5 leading-7`,children:e})},fe=({children:e})=>e?(0,k.jsx)(m,{components:de,children:ue(e.trim())}):(0,k.jsx)(k.Fragment,{}),pe=()=>{let e=le[d.applicationId]??`## 2257 Record-Keeping Requirements Compliance Statement

Last updated: Jan 10, 2024

All visual depictions displayed on this website, **SpicyChat.ai**, are exempt from the provision of 18 U.S.C. §2257, 2257A and/or 28 C.F.R. 75 because:

1. They do not portray actual human beings engaged in actual sexually explicit conduct.
2. They are exclusively artificial creations generated by Artificial Intelligence (AI).
3. No human models, actors, actresses, or other persons appear in any of the generated images on this website.

**SpicyChat.ai** is committed to only displaying AI-generated content that complies with all applicable laws and regulations. The AI-generated images on this website are created and provided with a strict adherence to ethical guidelines and do not involve the use or depiction of real humans.

For further inquiries or clarification regarding our compliance with 2257 regulations, please contact legal at nextday.ai .`;return(0,k.jsxs)(`div`,{className:`contents`,"data-testid":`S2257Page`,children:[(0,k.jsx)(r,{pageId:`2257`}),(0,k.jsx)(o,{children:(0,k.jsx)(s,{children:(0,k.jsx)(c,{})})}),(0,k.jsx)(fe,{children:e})]})},me=`# Terms and Conditions

Updated at July 23, 2026

## General Terms and Disclaimer

By accessing and using PixelChat.AI, You confirm that You are in agreement with and bound by the terms of service contained in the Terms & Conditions outlined below. These terms apply to the entire Service and any email or other type of communication between You and PixelChat.AI.

Under no circumstances shall PixelChat.AI team be liable for any direct, indirect, special, incidental or consequential damages, including, but not limited to, loss of data or profit, arising out of the use, or the inability to use, the materials on this site, even if PixelChat.AI team or an authorized representative has been advised of the possibility of such damages. PixelChat.AI is not responsible for any content, code or any other imprecision. If Your use of materials from this site results in the need for servicing, repair or correction of equipment or data, You assume any costs thereof.

PixelChat.AI will not be responsible for any outcome that may occur during the course of usage of our resources. We reserve the rights to change prices and revise the resources usage policy at any moment.

PixelChat.AI is a distributor and not a publisher of the content supplied by third parties; as such, PixelChat.AI exercises no editorial control over such content and makes no warranty or representation as to the accuracy, reliability or currency of any information, content, service or merchandise provided through or accessible via the PixelChat.AI Service.

PixelChat.AI is not responsible for content created by third parties, including any errors, omissions, or any resulting loss or damage. AI-generated chats can be unpredictable, and You should evaluate and bear the risks of using any content. If You rely on this content, You do so at Your own risk.

## License

PixelChat.AI grants You a revocable, non-exclusive, non-transferable, limited license to use the Service strictly in accordance with the terms of this Agreement and the Community Guidelines (the “License”).

These Terms & Conditions are a contract between You and PixelChat.AI (referred to in these Terms & Conditions as "PixelChat.AI", "us", "we" or "our"), the provider of the PixelChat.AI Website and App (which are collectively referred to in these Terms & Conditions as the "Service").

You agree to be bound by these Terms & Conditions. If You do not agree to these Terms & Conditions, please do not use the PixelChat.AI Service. In these Terms & Conditions, "You" refers both to You as an individual and to the entity You represent. If You violate any of these Terms & Conditions, we reserve the right to cancel Your account or block access to Your account without notice.

## Definitions and key terms

To help explain things as clearly as possible in this Terms & Conditions, every time any of these terms are referenced, are strictly defined as:

- **App**: PixelChat.AI’s mobile applications allowing You to gain access to use the License and access PixelChat.AI’s Service.

- **Chat**: an interactive exchange of messages between You and a Chatbot on PixelChat.AI, where You input commands, and the Chatbot generates responses.

- **Chatbot(s)**: an AI character created by using the Services, allowing Chat conversations powered by PixelChat.AI technologies using varied AI Models, including but not limited to Large Language Models. The Chats, avatars and conversations are fictional and shouldn’t be taken as real life situations and advice.

- **Cookie**: small amount of data generated by a website and saved by Your web browser. It is used to identify Your browser, provide analytics, remember information about You such as Your language preference or login information.

- **Community Guidelines**: refers to the Community Guidelines of the Service, including the guidance to create, interact and use the License in regards to chatbots.

- **Company**: when this terms mention “Company,” “we,” “us,” or “our,” it refers to PixelChat.AI, (Corporate Office), that is responsible for Your information under this Terms & Conditions.

- **Country**: where PixelChat.AI or the owners/founders of PixelChat.AI are based, in this case is Canada.

- **Device**: any internet connected device such as a phone, tablet, computer or any other device that can be used to visit PixelChat.AI and use the services.

- **Generations**: refers to the individual outputs or responses that the Chabots produces based on the input it receives from the use, such as a text response, an image, or another form of output.

- **Service**: refers to the service provided by PixelChat.AI through providing a License for the personal use of the Website and/or the App.

- **Third-party service**: refers to advertisers, contest sponsors, promotional and marketing partners, and others who provide our content or whose products or services we think may interest You.

- **Website**: PixelChat.AI’s website (located at PixelChat.AI) allowing You to gain access to use the License and access PixelChat.AI’s Service.

- **You/Your**: a person or entity that is registered and/or visiting with PixelChat.AI to use the Services.

## Restrictions

You agree not to, and You will not permit others to:
Provide a license, sell, rent, lease, assign, distribute, transmit, host, outsource, disclose or otherwise commercially exploit the Service or make the platform available to any third party.

Modify, make derivative works of, disassemble, decrypt, reverse compile or reverse engineer any part of the Service and its associated technologies.

Remove, alter or obscure any proprietary notice (including any notice of copyright or trademark) of PixelChat.AI or its affiliates, partners, suppliers or the licensors of the Service.

## Payment

PixelChat.AI uses third party solutions to process payments for subscriptions. We work with known providers who offer high quality security infrastructure to protect financial information. We work with them to implement all reasonable steps to prioritize the security of Your personal and payment information.

If You register to any of our recurring payment plans, You agree to pay all fees or charges to Your account for the Service in accordance with the fees, charges and billing terms in effect at the time that each fee or charge is due and payable. Unless otherwise indicated in an order form, You must provide PixelChat.AI with a valid credit card (Visa, MasterCard, Discover, Amex) or any other issuer accepted by us (“Payment Provider”) as a condition to signing up for one of our paid subscription plans. Your Payment Provider agreement governs Your use of the designated credit card account, and You must refer to that agreement and not these Terms to determine Your rights and liabilities with respect to Your Payment Provider. By providing PixelChat.AI with Your credit card number and associated payment information, You agree that PixelChat.AI is authorized to verify information immediately, and subsequently invoice Your account for all fees and charges due and payable to PixelChat.AI hereunder and that no additional notice or consent is required. You agree to immediately notify PixelChat.AI of any change in Your billing address or the credit card used for payment hereunder. PixelChat.AI reserves the right at any time to change its prices and billing methods, either immediately upon posting on our Website or App or by e-mail delivery to You.

Any attorney fees, court costs, or other costs incurred in collection of delinquent undisputed amounts shall be the responsibility of and paid for by You.

By accessing, using, or visiting the Service, any of its Content, functionalities, and services, You signify Your agreement to these Terms and Conditions including its policies and related guidelines (for instance, Community Guidelines), and our Privacy Policy, and incorporated herein by reference.

You are responsible for any third-party fees that You may incur when using the Service.

## Taxes

Value-Added Tax or VAT, sales tax or other excise tax may be included in, or added to, the price for Service made available to You for this Service depending on Your country, state, territory, city, or on other applicable local regulations. Tax rates may vary accordingly.

In the event the PixelChat.AI Service becomes taxable in Your jurisdiction during an ongoing subscription, You agree PixelChat.AI is allowed to change the total amount of the Payment that You owe for Your subscription, so that it covers the original amount of Your chosen subscription, plus the appropriate taxes as required by tax authorities.

## Data Accessibility and Retention

At PixelChat.AI, we take the privacy and security of Your personal information and chats seriously. Our commitment to protecting Your data is reflected in our internal policies and procedures.

_Employee and Contractor Access:_

Our employees and contractors strictly adhere to PixelChat.AI’s internal policy, which prohibits unauthorized access to users' personal information and chats.

All employees and contractors are required to sign a data protection agreement, ensuring they understand and commit to these stringent privacy measures.

_Continuous Improvement in Data Protection:_

We continuously enhance our data protection strategies, including implementing advanced encryption techniques and anonymization processes where appropriate.

Our security protocols are regularly reviewed and updated to safeguard against emerging threats and to maintain the highest standards of data protection.

_Data Retention Policy:_

PixelChat.AI retains personal information and chats for as long as necessary to provide our services, comply with legal obligations, resolve disputes, and enforce our agreements.

Once personal data is no longer needed for these purposes, we securely delete or anonymize it to prevent unauthorized access and ensure Your privacy. PixelChat.AI reserves the right to change its Data Retention Policy at any time, including the right to delete the Generations and Chat content without notice.

Users have the right to request the deletion of their personal data and chat history, subject to any legal obligations that may require us to retain certain information for a specified period.

By using PixelChat.AI, You trust us with Your data, and we are committed to honoring that trust with the utmost integrity and care.

## Refund Policy

Thanks for shopping at PixelChat.AI. We appreciate the fact that You like to buy the stuff we build. We also want to make sure You have a rewarding experience while You’re exploring, evaluating, and purchasing our products.

By placing an order or making a purchase at PixelChat.AI, You agree to the terms along with PixelChat.AI’s Refund Policy.

If, for any reason, You are not completely satisfied with any good or service that we provide, don't hesitate to contact us and we will discuss any of the issues You are going through with our product.

## Your Suggestions

Any feedback, comments, ideas, improvements or suggestions (collectively, "Suggestions") provided by You to PixelChat.AI with respect to the Service shall remain the sole and exclusive property of PixelChat.AI.

PixelChat.AI shall be free to use, copy, modify, publish, or redistribute the Suggestions for any purpose and in any way without any credit or any compensation to You.

## Your Consent

We've updated our Terms & Conditions to provide You with complete transparency into what is being set when You visit our site and how it's being used. By using our Service, registering an account, or making a purchase, You hereby consent to our Terms & Conditions.

## Communication Preferences

By registering for an account, You consent to receive electronic communications from the PixelChat.AI relating to Your account. Communications may involve sending emails to Your email address provided during registration or posting communications on the Service. Communications will include notices about Your account (e.g., payment authorizations, change in password or payment method, confirmation emails, and other transactional information) and are part of Your relationship with the PixelChat.AI. You acknowledge that any notices, agreements, disclosures, or other communications that the PixelChat.AI sends You electronically will satisfy any legal communication requirements, including that these communications be in writing. The PixelChat.AI recommends that You keep copies of electronic communications by printing a paper copy or saving an electronic copy. You also consent to receive certain other communications from the PixelChat.AI, including newsletters about new features and content, special offers, promotional announcements, and customer surveys via email or other methods. You acknowledge that communications You receive from the PixelChat.AI may contain sexually explicit material unsuitable for minors. If You no longer want to receive certain non-transactional communications, please review the Privacy Policy regarding opting out of marketing communications.

## Links to Other Websites

This Terms & Conditions applies only to the Services. The Services may contain links to other websites not operated or controlled by PixelChat.AI. We are not responsible for the content, accuracy or opinions expressed in such websites, and such websites are not investigated, monitored or checked for accuracy or completeness by us. Please remember that when You use a link to go from the Services to another website, our Terms & Conditions are no longer in effect. Your browsing and interaction on any other website, including those that have a link on our platform, is subject to that website’s own rules and policies. Such third parties may use their own cookies or other methods to collect information about You.

## Cookies

PixelChat.AI uses "Cookies" to identify the areas of our Service that You have visited. A Cookie is a small piece of data stored on Your computer or mobile device by Your web browser. We use Cookies to enhance the performance and functionality of our Service but are non-essential to their use. However, without these cookies, certain functionality may become unavailable or You would be required to enter Your login details every time You visit the Service as we would not be able to remember that You had logged in previously. Most web browsers can be set to disable the use of Cookies. However, if You disable Cookies, You may not be able to access functionality on our Service correctly or at all. We never place Personally Identifiable Information in Cookies.

## Changes To The Services

You acknowledge and agree that PixelChat.AI may stop (permanently or temporarily) providing the Service (or any features within the Service) to You or to users generally at PixelChat.AI’s sole discretion, without prior notice to You. You may stop using the Service at any time. You do not need to specifically inform PixelChat.AI when You stop using the Service. You acknowledge and agree that if PixelChat.AI disables access to Your account, You may be prevented from accessing the Service, Your account details or any files or other materials which is contained in Your account.

## Updates to Our Service

PixelChat.AI reserves the right to modify, suspend or discontinue, temporarily or permanently, the Service or any service to which it connects, with or without notice and without liability to You.

PixelChat.AI may from time to time provide enhancements or improvements to the features/ functionality of the Service, which may include patches, bug fixes, updates, upgrades and other modifications ("Updates").

Updates may modify or delete certain features and/or functionalities of the Service. You agree that PixelChat.AI has no obligation to (i) provide any Updates, or (ii) continue to provide or enable any particular features and/or functionalities of the Service to You.

You further agree that all Updates will be (i) deemed to constitute an integral part of the Service, and (ii) subject to the terms and conditions of this Agreement.

## Third-Party Services

We may display, include or make available third-party content (including data, information, applications and other products services) or provide links to third-party websites or services ("Third- Party Services").

You acknowledge and agree that PixelChat.AI shall not be responsible for any Third-Party Services, including their accuracy, completeness, timeliness, validity, copyright compliance, legality, decency, quality or any other aspect thereof. PixelChat.AI does not assume and shall not have any liability or responsibility to You or any other person or entity for any Third-Party Services.

Third-Party Services and links thereto are provided solely as a convenience to You and You access and use them entirely at Your own risk and subject to such third parties' terms and conditions.

## Submissions and Privacy

In the event that You submit or post any ideas, creative suggestions, designs, photographs, information, advertisements, data or proposals, including ideas for new or improved products, services, features, technologies or promotions, You expressly agree that such submissions will automatically be treated as non-confidential and non-proprietary and PixelChat.AI will be allowed to use as per these Terms and Conditions without any compensation or credit to You whatsoever. PixelChat.AI and its affiliates shall have no obligations with respect to such submissions or posts and may use the ideas contained in such submissions or posts for any purposes in any medium in perpetuity, including, but not limited to, developing, manufacturing, and marketing products and services using such ideas.

## Promotions

PixelChat.AI may, from time to time, include contests, promotions, sweepstakes, or other activities (“Promotions”) that require You to submit material or information concerning Yourself. Please note that all Promotions may be governed by separate rules that may contain certain eligibility requirements, such as restrictions as to age and geographic location. You are responsible to read all Promotions rules to determine whether or not You are eligible to participate. If You enter any Promotion, You agree to abide by and to comply with all Promotions Rules.

Additional terms and conditions may apply to purchases of goods or services on or through the Services, which terms and conditions are made a part of this Agreement by this reference.

## Term and Termination

This Agreement shall remain in effect until terminated by You or PixelChat.AI.

PixelChat.AI may, in its sole discretion, at any time and for any or no reason, suspend or terminate this Agreement with or without prior notice.

This Agreement will terminate immediately, without prior notice from PixelChat.AI, in the event that You fail to comply with any provision of this Agreement. You may also terminate this Agreement by deleting the Service and all copies thereof from Your computer.

Upon termination of this Agreement, You shall cease all use of the Service and delete all copies of the Service from Your computer.

Termination of this Agreement will not limit any of PixelChat.AI's rights or remedies at law or in equity in case of breach by You (during the term of this Agreement) of any of Your obligations under the present Agreement.

California Residents. If You reside in California, and if You have exercised Your right to delete their information, the PixelChat.AI will be unable to assist You regarding notice of unauthorized use of the Services.

## Copyright Infringement Notice

If You are a copyright owner or such owner’s agent and believe any material on our Service constitutes an infringement on Your copyright, please contact us setting forth the following information: (a) a physical or electronic signature of the copyright owner or a person authorized to act on his behalf; (b) identification of the material that is claimed to be infringing; (c) Your contact information, including Your address, telephone number, and an email; (d) a statement by You that You have a good faith belief that use of the material is not authorized by the copyright owners; and (e) the statement that the information in the notification is accurate, and, under penalty of perjury You are authorized to act on behalf of the owner.

## Indemnification

You agree to indemnify and hold PixelChat.AI and its parents, subsidiaries, affiliates, officers, employees, agents, partners and licensors (if any) harmless from any claim or demand, including reasonable attorneys' fees, due to or arising out of Your: (a) use of the Service; (b) violation of this Agreement or any law or regulation; or (c) violation of any right of a third party.

## No Warranties

The Service is provided to You "AS IS" and "AS AVAILABLE" and with all faults and defects without warranty of any kind. To the maximum extent permitted under applicable law, PixelChat.AI, on its own behalf and on behalf of its affiliates and its and their respective licensors and service providers, expressly disclaims all warranties, whether express, implied, statutory or otherwise, with respect to the Service, including all implied warranties of merchantability, fitness for a particular purpose, title and non-infringement, and warranties that may arise out of course of dealing, course of performance, usage or trade practice. Without limitation to the foregoing, PixelChat.AI provides no warranty or undertaking, and makes no representation of any kind that the Service will meet Your requirements, achieve any intended results, be compatible or work with any other software, websites, systems or services, operate without interruption, meet any performance or reliability standards or be error free or that any errors or defects can or will be corrected.

Without limiting the foregoing, neither PixelChat.AI nor any PixelChat.AI's provider makes any representation or warranty of any kind, express or implied: (i) as to the operation or availability of the Service, or the information, content, and materials or products included thereon; (ii) that the Service will be uninterrupted or error-free; (iii) as to the accuracy, reliability, or currency of any information or content provided through the Service; or (iv) that the Service, its servers, the content, or e-mails sent from or on behalf of PixelChat.AI are free of viruses, scripts, trojan horses, worms, malware, timebombs or other harmful components.

Some jurisdictions do not allow the exclusion of or limitations on implied warranties or the limitations on the applicable statutory rights of a consumer, so some or all of the above exclusions and limitations may not apply to You.

## Exclusion of Damages; Exclusive Remedy and Limitation of Liability

Unless caused by gross negligence or intentional misconduct, the PixelChat.AI, its directors, officers, employees, agents, subsidiaries, affiliates, licensors, content providers, and service providers will not be liable to You for any direct, indirect, special (including so-called consequential damages), statutory, punitive, or exemplary damages arising out of or relating to Your access or Your inability to access the Service or its content. This exclusion applies regardless of the theory of liability and even if You told the PixelChat.AI or it knew or should have known about the possibility of damages.

The PixelChat.AI, its directors, officers, employees, agents, subsidiaries, affiliates, licensors, content providers, and service providers will not be liable to You for any damages for (1) personal injury, (2) pain and suffering, (3) emotional distress, (4) loss of revenue, (5) loss of profits, (6) loss of business or anticipated savings, (7) loss of use, (8) loss of goodwill, (9) loss of data, (10) loss of privacy, or (11) computer failure related to Your access of or Your inability to access the Service or the content. This exclusion applies regardless of the theory of liability and even if You told the PixelChat.AI or it knew or should have known about the possibility of damages.

If You are dissatisfied with the Services or have any other complaint, Your exclusive remedy is to stop using the the Services. The PixelChat.AI's maximum liability to You for any claim will not exceed the greater of $200 and the amount You have paid to the PixelChat.AI for the applicable purchase out of which liability arose, even if that remedy fails of its essential purpose.

Waiver of California Civil Code Section 1542-California Residents Only. For the releases of liability set out in this agreement, You acknowledge that You understand the consequences of entering into the general release and discharge of all known and unknown claims as stated in this agreement and that You are familiar with the provisions of section 1542 of the California Civil Code, which provides that: A general release does not extend to claims that the creditor or releasing party does not know or suspect to exist in his or her favor at the time of executing the release and that, if known by him or her, would have materially affected his or her settlement with the debtor or released party. You waive all rights under section 1542 and any other federal or state statutes or laws of similar effect.

Scope of Disclaimers, Exclusions, and Limitations. The disclaimers, exclusions, and limitations stated in the previous sections apply to the greatest extent allowed by law, but no more. PixelChat.AI does not intend to deprive You of any mandatory protections provided to You by law. Because some jurisdictions may prohibit the disclaimer of some warranties, the exclusion of some damages, or other matters, one or more of the disclaimers, exclusions, or limitations might not apply to You.

Notwithstanding any damages that You might incur, the entire liability of PixelChat.AI and any of its suppliers under any provision of this Agreement and Your exclusive remedy for all of the foregoing shall be limited to the amount actually paid by You for the Service.

To the maximum extent permitted by applicable law, in no event shall PixelChat.AI or its suppliers be liable for any special, incidental, indirect, or consequential damages whatsoever (including, but not limited to, damages for loss of profits, for loss of data or other information, for business interruption, for personal injury, for loss of privacy arising out of or in any way related to the use of or inability to use the Service, third-party software and/or third-party hardware used with the Service, or otherwise in connection with any provision of this Agreement), even if PixelChat.AI or any supplier has been advised of the possibility of such damages and even if the remedy fails of its essential purpose.

Some states/jurisdictions do not allow the exclusion or limitation of incidental or consequential damages, so the above limitation or exclusion may not apply to You.

## Severability

If any provision of this Agreement is held to be unenforceable or invalid, such provision will be changed and interpreted to accomplish the objectives of such provision to the greatest extent possible under applicable law and the remaining provisions will continue in full force and effect.

This Agreement, together with the Privacy Policy and any other legal notices published by PixelChat.AI on the Services, shall constitute the entire agreement between You and PixelChat.AI concerning the Services. If any provision of this Agreement is deemed invalid by a court of competent jurisdiction, the invalidity of such provision shall not affect the validity of the remaining provisions of this Agreement, which shall remain in full force and effect. No waiver of any term of this Agreement shall be deemed a further or continuing waiver of such term or any other term, and PixelChat.AI’s failure to assert any right or provision under this Agreement shall not constitute a waiver of such right or provision. YOU AND PixelChat.AI AGREE THAT ANY CAUSE OF ACTION ARISING OUT OF OR RELATED TO THE SERVICES MUST COMMENCE WITHIN ONE (1) YEAR AFTER THE CAUSE OF ACTION ACCRUES. OTHERWISE, SUCH CAUSE OF ACTION IS PERMANENTLY BARRED.

## Waiver

Except as provided herein, the failure to exercise a right or to require performance of an obligation under this Agreement shall not effect a party's ability to exercise such right or require such performance at any time thereafter nor shall be the waiver of a breach constitute waiver of any subsequent breach.

No failure to exercise, and no delay in exercising, on the part of either party, any right or any power under this Agreement shall operate as a waiver of that right or power. Nor shall any single or partial exercise of any right or power under this Agreement preclude further exercise of that or any other right granted herein. In the event of a conflict between this Agreement and any applicable purchase or other terms, the terms of this Agreement shall govern.

## Amendments to this Agreement

PixelChat.AI reserves the right, at its sole discretion, to modify or replace this Agreement at any time. If a revision is material we will provide at least 30 days' notice prior to any new terms taking effect. What constitutes a material change will be determined at our sole discretion.

By continuing to access or use our Service after any revisions become effective, You agree to be bound by the revised terms. If You do not agree to the new terms, You are no longer authorized to use PixelChat.AI.

# Intellectual Property Rights

## Content You Submit

When You submit content to PixelChat.AI, You are confirming that You either own the content (including all copyrights and rights of publicity) or have obtained all necessary permissions to submit it.

You retain ownership of Your content, but by submitting it, You give PixelChat.AI permission to use it in various ways, such as copying, displaying, selling, distributing, and modifying it, across any medium or technology now known or developed in the future. This permission is nonexclusive, worldwide, royalty-free, fully paid up, transferable, sublicensable, perpetual, and irrevocable. We may also share, sell this permission with others we have contracts with, and disclose the content to third parties if necessary.

We may access, review, edit, and delete Your content at any time and for any reason, especially to improve our services or if we believe the content violates our terms or any laws.

## Chatbots and Generations

When You create a Chatbot using our services, You own that Chatbot. You also own any content (avatar, text, images, audio, or video) generated by Your own interactions with that Chatbot.

By using our services, You grant PixelChat.AI the right to use Your Chatbot and Generations and Chats from that Chatbot in any way, including copying, displaying, selling, distributing, and modifying it, for any purpose, in any form or medium. This permission is nonexclusive, worldwide, royalty-free, fully paid up, transferable, sublicensable, perpetual, and irrevocable.

When You interact with a Chatbot created by PixelChat.AI or another user, the Chatbot itself and other content remain the property of PixelChat.AI or the original creator. You grant PixelChat.AI the same broad rights to use the content generated from these Chats.

While PixelChat.AI has the right to and will use, sell, license the content generated through chats for the proper working of the Service, promotion and this License, PixelChat.AI does NOT own the said Chats and Generations.

## Services Content, Software, and Trademarks

The content and features of PixelChat.AI are protected by intellectual property laws. You agree not to use any automated methods to gather data from our services. If You are blocked from accessing our services, You agree not to attempt to bypass this block.

The name and logos of PixelChat.AI are trademarks of PixelChat.AI. Other trademarks used on our services belong to their respective owners. Using these trademarks without permission is prohibited.

The Service and its entire contents, features and functionality (including but not limited to all information, software, text, displays, images, video and audio, and the design, selection and arrangement thereof), are owned by PixelChat.AI, its licensors or other providers of such material and are protected by Canada and international copyright, trademark, patent, trade secret and other intellectual property or proprietary rights laws. The material may not be copied, modified, reproduced, downloaded or distributed in any way, in whole or in part, without the express prior written permission of PixelChat.AI, unless and except as is expressly provided in these Terms & Conditions. Any unauthorized use of the material is prohibited.

## Third-Party Material

PixelChat.AI is not responsible for content created by third parties, including any errors, omissions, or any resulting loss or damage. AI-generated chats can be unpredictable, and You should evaluate and bear the risks of using any content. If You rely on this content, You do so at Your own risk.

We have the right to refuse or remove any content at our discretion, especially if it violates our terms or is deemed objectionable.

## Legal Compliance and Data Preservation

While we do not offer and disclose content, data and chats without an official request from the authorities, PixelChat.AI may preserve and disclose content and metadata to comply with laws, enforce our terms, respond to claims, or protect the rights and safety of PixelChat.AI, our users, and the public.

These terms are designed to protect both Your rights and the operational needs of PixelChat.AI. You maintain ownership of Your content and generated content, while granting PixelChat.AI broad rights to use it. We set clear guidelines to ensure responsible use of our services and handling of third-party content.

## Agreement to Arbitrate

This section applies to any dispute EXCEPT IT DOESN’T INCLUDE A DISPUTE RELATING TO CLAIMS FOR INJUNCTIVE OR EQUITABLE RELIEF REGARDING THE ENFORCEMENT OR VALIDITY OF YOUR OR PixelChat.AI’s INTELLECTUAL PROPERTY RIGHTS. The term “dispute” means any dispute, action, or other controversy between You and PixelChat.AI concerning the Services or this agreement, whether in contract, warranty, tort, statute, regulation, ordinance, or any other legal or equitable basis. “Dispute” will be given the broadest possible meaning allowable under law.

You agree to an arbitration on an individual basis. In any dispute, neither You nor PixelChat.AI will be entitled to join or consolidate claims by or against other Users in court or in arbitration or otherwise participate in any claim as a class representative, class member, or in a private attorney general capacity. The arbitral tribunal will not consolidate more than one person's claims and will not otherwise preside over any form of a representative or class proceeding. The arbitral tribunal has no power to consider the enforceability of this class arbitration waiver and any challenge to the class arbitration waiver may only be raised in a court of competent jurisdiction.

_Notice of Dispute_

In the event of a dispute, You or PixelChat.AI must give the other a Notice of Dispute, which is a written statement that sets forth the name, address, and contact information of the party giving it, the facts giving rise to the dispute, and the relief requested. You must send any Notice of Dispute via email to: support@pixelchat.ai PixelChat.AI will send any Notice of Dispute to You by mail to Your address if we have it, or otherwise to Your email address. You and PixelChat.AI will attempt to resolve any dispute through informal negotiation within sixty (60) days from the date the Notice of Dispute is sent. After sixty (60) days, You or PixelChat.AI may commence arbitration.

_Binding Arbitration_

If You and PixelChat.AI don’t resolve any dispute by informal negotiation, any other effort to resolve the dispute will be conducted exclusively by binding arbitration as described in this section. You are giving up the right to litigate (or participate in as a party or class member) all disputes in court before a judge or jury. The dispute shall be settled by binding arbitration in accordance with the commercial arbitration rules of the ADR Institute of Canada. Either party may seek any interim or preliminary injunctive relief from any court of competent jurisdiction, as necessary to protect the party’s rights or property pending the completion of arbitration. Any and all legal, accounting, and other costs, fees, and expenses incurred by the prevailing party shall be borne by the non-prevailing party.

This section also does not apply to a dispute over a content removal request that is subject to independent review under our Complaint and Content Removal Policy; such a dispute will be resolved as set out in that policy. All other disputes, including any dispute concerning PixelChat.AI's removal or restriction of any content or account, are governed by this section.

## Governing Law and Jurisdiction

Quebec, Canada law governs all adversarial proceedings arising out of this agreement or access or use of the Service. This agreement's predominant purpose is providing services and licensing access to intellectual property and not a "sale of goods." The United Nations Convention on Contracts for the International Sale of Goods will not govern this agreement, the application of which is expressly excluded.

Except for disputes subject to arbitration, all disputes arising out of or relating to the Services or this agreement will be subject to the exclusive jurisdiction and venue of the courts of the court of Montreal, Quebec, Canada. Each party hereby submits to the personal jurisdiction of the Montreal, Quebec, Canada, to resolve all disputes not subject to arbitration. Each party hereby waives any right to seek another forum or venue because of improper or inconvenient forum.

Each party waives its right to a jury trial in proceedings arising out of or relating to this agreement. Either party may enforce this waiver up to and including the first day of trial.

## Miscellaneous

Any waiver of any provision of these Terms & Conditions will be effective only if in writing and signed by an authorized representative of PixelChat.AI. PixelChat.AI operates and controls the PixelChat.AI Service from its offices in Canada. The Service is not intended for distribution to or use by any person or entity in any jurisdiction or country where such distribution or use would be contrary to law or regulation. Accordingly, those persons who choose to access the PixelChat.AI Service from other locations do so on their own initiative and are solely responsible for compliance with local laws, if and to the extent local laws are applicable. These Terms & Conditions (which include and incorporate the PixelChat.AI Privacy Policy) contains the entire understanding, and supersedes all prior understandings, between You and PixelChat.AI concerning its subject matter, and cannot be changed or modified by You. The section headings used in this Agreement are for convenience only and will not be given any legal import.

_Notices_

(a) Notice to PixelChat.AI. You may notify PixelChat.AI by email at support@pixelchat.ai unless a specific email address is given for providing notice. PixelChat.AI may change its contact information on one or more occasions by posting the change on the Service. Please check the Service for the most current information for notifying the Company.

(b) Notice to You-Electronic Notice. You consent to receive any notice from PixelChat.AI in electronic form either (1) by email to the last known email address PixelChat.AI has for You or (2) by posting the notice on a place on the Service chosen for this purpose. You state that any email address You gave PixelChat.AI for contacting You is a valid email address for receiving notice.

_Force Majeure_

PixelChat.AI is not responsible for any failure to perform if unforeseen circumstances or causes beyond its reasonable control delays or continues to delay its performance, including (a) acts of God, including fire, flood, earthquakes, hurricanes, tropical storms, or other natural disasters; (b) war, riot, arson, embargoes, acts of civil or military authority, or terrorism; (c) fiber cuts; (d) strikes or shortages in transportation, facilities, fuel, energy, labor, or materials; (e) failure of the telecommunications or information services infrastructure; and (f) hacking, SPAM, or any failure of a computer, server, network, or software.

_No Third-Party Beneficiaries_

Except for the Indemnified Parties, who are third-party beneficiaries of this agreement, this agreement does not, and the parties do not intend it to, confer any rights or remedies on any person other than the parties to this agreement.

_Relationship of the Parties_

This agreement does not, and the parties do not intend it to, create a partnership, joint venture, agency, franchise, or employment relationship between the parties and the parties expressly disclaim the existence of any of these relationships between them. Neither party is the agent for the other, and neither party may bind the other on any agreement with a third party.

_Binding Effect_

This agreement benefits and binds the parties and their respective heirs, successors, and permitted assigns.

_Electronic Communications Not Private_

PixelChat.AI does not provide facilities for sending or receiving confidential electronic communications. You should consider all messages sent to PixelChat.AI or from PixelChat.AI as open communications readily accessible to the public. You should not use the Service to send or receive messages that You only intend the sender and named recipients to read. Users or operators of the Service may read all messages You send to the Service regardless of whether they are intended recipients.

_Electronic Signatures_

Any affirmation, assent, or agreement You send through the Service will bind You. You acknowledge that when You click on an "I agree," "I consent," or other similarly worded "button" or entry field with Your mouse, keystroke, or other device, Your agreement or consent will be legally binding and enforceable and the legal equivalent of Your handwritten signature.

_Good standing_
Users who want to gain access to the members-only area of the Service must be a member in good standing. PixelChat.AI posts the current Fees for the Service on the registration page. PixelChat.AI may change the Fees at any time. Users may contact PixelChat.AI at support@pixelchat.ai to resolve any billing disputes or to receive further information about the Service.

_Consumer Rights Information-California Residents Only_

In compliance with section 1789 of the California Civil Code, please note the following:

NextDay AI Incorporated. 4388 Saint-Denis, suite 200, Montreal, Quebec, H2J2L1, Canada

support@pixelchat.ai // 514-286-0020

Complaints-California Residents Only. 
You may contact in writing the Complaint Assistance Unit of the Division of Consumer Services of the Department of Consumer Affairs at 1020 North Street, #501, Sacramento, California 95814, or by telephone at +1 (916) 445-1254.

## Prohibited Content
You may not create, generate, upload, request, share, or otherwise make available through the Service any content that is illegal or that violates our Community Guidelines. Prohibited content includes, but is not limited to:

- content that depicts, sexualizes, or otherwise involves minors, including AI-generated or fictional depictions of minors;

- real photographs or AI-generated portraits that depict or resemble actual individuals, regardless of whether those individuals are public or private. AI-generated, edited or modified photographs of real people, including composites, morphs, or deepfakes;

- content that depicts or sexualizes a real, identifiable person in sexual or intimate content, including AI-generated, edited, or deepfake depictions;

- non-consensual sexual activity, or sexual activity involving any person who is unable to give consent;

- content depicting incest or suggesting incestuous relationships;

- bestiality or acts involving animals in a sexual context;

- sexual violence, including rape or the depiction of sexual assault;

- sexual content depicting persons who are intoxicated, drugged, or otherwise incapacitated;

- hate speech, discrimination or hostility towards any race, religion, gender, nationality, or sexual orientation.

This list is not exhaustive. PixelChat.AI may remove any content that violates this policy or that it otherwise considers objectionable, and may suspend or terminate the account of any user responsible. Further detail is set out in our Community Guidelines.

## Human Trafficking, Sexual Exploitation and Related Offenses

PixelChat.AI maintains a zero-tolerance policy toward human trafficking, sex trafficking, and the commercial sexual exploitation of any person. PixelChat.AI does not permit the Service to be used in any manner that is associated with, assists, or facilitates human trafficking, sex trafficking, prostitution, or any related exploitation. All persons depicted in content on the Service must be adults, and all such content must be consensual. Any content found to violate this policy will be removed, and PixelChat.AI may suspend or terminate the account of any responsible user without notice. Suspected violations may be reported to law enforcement and the appropriate authorities as described under "Law Enforcement" below.

## Law Enforcement

Where PixelChat.AI becomes aware of apparent child sexual abuse material (CSAM) — including AI-generated or computer-generated depictions of minors — or other apparent child sexual exploitation, it reports such material to the appropriate authorities and child protection organizations as required by applicable law. Suspected violations regarding human trafficking, sex trafficking, and the commercial sexual exploitation of any person may also be reported to appropriate authorities.

PixelChat.AI otherwise cooperates with law enforcement and responds to valid legal process, and may report conduct that poses an imminent threat to the safety of any person. Law enforcement officials may contact PixelChat.AI at support@pixelchat.ai to submit a request or report. As described under "Legal Compliance and Data Preservation" above, PixelChat.AI may preserve and disclose content and metadata to comply with applicable law, respond to valid legal requests, and protect the rights and safety of PixelChat.AI, its users, and the public.

## Complaint and Content Removal Policy

PixelChat.AI operates a [Complaint and Content Removal Policy](/complaint), which is incorporated into these Terms & Conditions by reference. It describes how to report content or conduct that may be illegal or otherwise violate this agreement, how content removal requests and appeals are handled, and how certain content removal disagreements are resolved by independent review. You state that You will not make any complaint or request that is wholly unjustified, abusive, or made in bad faith. If PixelChat.AI determines that You have breached this warranty, PixelChat.AI may suspend or terminate Your account.

## Your Comments and Concerns.

The Service is operated by NextDay AI Incorporated. You should direct all other feedback, comments, requests for technical support, and other communications relating to the Service to us at support@pixelchat.ai.

## Child Sexual Abuse

All abuse notices, including alleged child sexual abuse material (CSAM), should be directed to support@pixelchat.ai.

## Entire Agreement

The Agreement constitutes the entire agreement between You and PixelChat.AI regarding Your use of the Service and supersedes all prior and contemporaneous written or oral agreements between You and PixelChat.AI.

You may be subject to additional terms and conditions that apply when You use or purchase other PixelChat.AI's services, which PixelChat.AI will provide to You at the time of such use or purchase.

## Contact Us

Don't hesitate to contact us if You have any questions.

Via Email: support@pixelchat.ai
`,he=`# Terms and Conditions

Updated at July 23, 2026

## General Terms and Disclaimer

By accessing and using SecretMate.AI, You confirm that You are in agreement with and bound by the terms of service contained in the Terms & Conditions outlined below. These terms apply to the entire Service and any email or other type of communication between You and SecretMate.AI.

Under no circumstances shall SecretMate.AI team be liable for any direct, indirect, special, incidental or consequential damages, including, but not limited to, loss of data or profit, arising out of the use, or the inability to use, the materials on this site, even if SecretMate.AI team or an authorized representative has been advised of the possibility of such damages. SecretMate.AI is not responsible for any content, code or any other imprecision. If Your use of materials from this site results in the need for servicing, repair or correction of equipment or data, You assume any costs thereof.

SecretMate.AI will not be responsible for any outcome that may occur during the course of usage of our resources. We reserve the rights to change prices and revise the resources usage policy at any moment.

SecretMate.AI is a distributor and not a publisher of the content supplied by third parties; as such, SecretMate.AI exercises no editorial control over such content and makes no warranty or representation as to the accuracy, reliability or currency of any information, content, service or merchandise provided through or accessible via the SecretMate.AI Service.

SecretMate.AI is not responsible for content created by third parties, including any errors, omissions, or any resulting loss or damage. AI-generated chats can be unpredictable, and You should evaluate and bear the risks of using any content. If You rely on this content, You do so at Your own risk.

## License

SecretMate.AI grants You a revocable, non-exclusive, non-transferable, limited license to use the Service strictly in accordance with the terms of this Agreement and the Community Guidelines (the “License”).

These Terms & Conditions are a contract between You and SecretMate.AI (referred to in these Terms & Conditions as "SecretMate.AI", "us", "we" or "our"), the provider of the SecretMate.AI Website and App (which are collectively referred to in these Terms & Conditions as the "Service").

You agree to be bound by these Terms & Conditions. If You do not agree to these Terms & Conditions, please do not use the SecretMate.AI Service. In these Terms & Conditions, "You" refers both to You as an individual and to the entity You represent. If You violate any of these Terms & Conditions, we reserve the right to cancel Your account or block access to Your account without notice.

## Definitions and key terms

To help explain things as clearly as possible in this Terms & Conditions, every time any of these terms are referenced, are strictly defined as:

- **App**: SecretMate.AI’s mobile applications allowing You to gain access to use the License and access SecretMate.AI’s Service.

- **Chat**: an interactive exchange of messages between You and a Chatbot on SecretMate.AI, where You input commands, and the Chatbot generates responses.

- **Chatbot(s)**: an AI character created by using the Services, allowing Chat conversations powered by SecretMate.AI technologies using varied AI Models, including but not limited to Large Language Models. The Chats, avatars and conversations are fictional and shouldn’t be taken as real life situations and advice.

- **Cookie**: small amount of data generated by a website and saved by Your web browser. It is used to identify Your browser, provide analytics, remember information about You such as Your language preference or login information.

- **Community Guidelines**: refers to the Community Guidelines of the Service, including the guidance to create, interact and use the License in regards to chatbots.

- **Company**: when this terms mention “Company,” “we,” “us,” or “our,” it refers to SecretMate.AI, (Corporate Office), that is responsible for Your information under this Terms & Conditions.

- **Country**: where SecretMate.AI or the owners/founders of SecretMate.AI are based, in this case is Canada.

- **Device**: any internet connected device such as a phone, tablet, computer or any other device that can be used to visit SecretMate.AI and use the services.

- **Generations**: refers to the individual outputs or responses that the Chabots produces based on the input it receives from the use, such as a text response, an image, or another form of output.

- **Service**: refers to the service provided by SecretMate.AI through providing a License for the personal use of the Website and/or the App.

- **Third-party service**: refers to advertisers, contest sponsors, promotional and marketing partners, and others who provide our content or whose products or services we think may interest You.

- **Website**: SecretMate.AI’s website (located at SecretMate.AI) allowing You to gain access to use the License and access SecretMate.AI’s Service.

- **You/Your**: a person or entity that is registered and/or visiting with SecretMate.AI to use the Services.

## Restrictions

You agree not to, and You will not permit others to:
Provide a license, sell, rent, lease, assign, distribute, transmit, host, outsource, disclose or otherwise commercially exploit the Service or make the platform available to any third party.

Modify, make derivative works of, disassemble, decrypt, reverse compile or reverse engineer any part of the Service and its associated technologies.

Remove, alter or obscure any proprietary notice (including any notice of copyright or trademark) of SecretMate.AI or its affiliates, partners, suppliers or the licensors of the Service.

## Payment

SecretMate.AI uses third party solutions to process payments for subscriptions. We work with known providers who offer high quality security infrastructure to protect financial information. We work with them to implement all reasonable steps to prioritize the security of Your personal and payment information.

If You register to any of our recurring payment plans, You agree to pay all fees or charges to Your account for the Service in accordance with the fees, charges and billing terms in effect at the time that each fee or charge is due and payable. Unless otherwise indicated in an order form, You must provide SecretMate.AI with a valid credit card (Visa, MasterCard, Discover, Amex) or any other issuer accepted by us (“Payment Provider”) as a condition to signing up for one of our paid subscription plans. Your Payment Provider agreement governs Your use of the designated credit card account, and You must refer to that agreement and not these Terms to determine Your rights and liabilities with respect to Your Payment Provider. By providing SecretMate.AI with Your credit card number and associated payment information, You agree that SecretMate.AI is authorized to verify information immediately, and subsequently invoice Your account for all fees and charges due and payable to SecretMate.AI hereunder and that no additional notice or consent is required. You agree to immediately notify SecretMate.AI of any change in Your billing address or the credit card used for payment hereunder. SecretMate.AI reserves the right at any time to change its prices and billing methods, either immediately upon posting on our Website or App or by e-mail delivery to You.

Any attorney fees, court costs, or other costs incurred in collection of delinquent undisputed amounts shall be the responsibility of and paid for by You.

By accessing, using, or visiting the Service, any of its Content, functionalities, and services, You signify Your agreement to these Terms and Conditions including its policies and related guidelines (for instance, Community Guidelines), and our Privacy Policy, and incorporated herein by reference.

You are responsible for any third-party fees that You may incur when using the Service.

## Taxes

Value-Added Tax or VAT, sales tax or other excise tax may be included in, or added to, the price for Service made available to You for this Service depending on Your country, state, territory, city, or on other applicable local regulations. Tax rates may vary accordingly.

In the event the SecretMate.AI Service becomes taxable in Your jurisdiction during an ongoing subscription, You agree SecretMate.AI is allowed to change the total amount of the Payment that You owe for Your subscription, so that it covers the original amount of Your chosen subscription, plus the appropriate taxes as required by tax authorities.

## Data Accessibility and Retention

At SecretMate.AI, we take the privacy and security of Your personal information and chats seriously. Our commitment to protecting Your data is reflected in our internal policies and procedures.

_Employee and Contractor Access:_

Our employees and contractors strictly adhere to SecretMate.AI’s internal policy, which prohibits unauthorized access to users' personal information and chats.

All employees and contractors are required to sign a data protection agreement, ensuring they understand and commit to these stringent privacy measures.

_Continuous Improvement in Data Protection:_

We continuously enhance our data protection strategies, including implementing advanced encryption techniques and anonymization processes where appropriate.

Our security protocols are regularly reviewed and updated to safeguard against emerging threats and to maintain the highest standards of data protection.

_Data Retention Policy:_

SecretMate.AI retains personal information and chats for as long as necessary to provide our services, comply with legal obligations, resolve disputes, and enforce our agreements.

Once personal data is no longer needed for these purposes, we securely delete or anonymize it to prevent unauthorized access and ensure Your privacy. SecretMate.AI reserves the right to change its Data Retention Policy at any time, including the right to delete the Generations and Chat content without notice.

Users have the right to request the deletion of their personal data and chat history, subject to any legal obligations that may require us to retain certain information for a specified period.

By using SecretMate.AI, You trust us with Your data, and we are committed to honoring that trust with the utmost integrity and care.

## Refund Policy

Thanks for shopping at SecretMate.AI. We appreciate the fact that You like to buy the stuff we build. We also want to make sure You have a rewarding experience while You’re exploring, evaluating, and purchasing our products.

By placing an order or making a purchase at SecretMate.AI, You agree to the terms along with SecretMate.AI’s Refund Policy.

If, for any reason, You are not completely satisfied with any good or service that we provide, don't hesitate to contact us and we will discuss any of the issues You are going through with our product.

## Your Suggestions

Any feedback, comments, ideas, improvements or suggestions (collectively, "Suggestions") provided by You to SecretMate.AI with respect to the Service shall remain the sole and exclusive property of SecretMate.AI.

SecretMate.AI shall be free to use, copy, modify, publish, or redistribute the Suggestions for any purpose and in any way without any credit or any compensation to You.

## Your Consent

We've updated our Terms & Conditions to provide You with complete transparency into what is being set when You visit our site and how it's being used. By using our Service, registering an account, or making a purchase, You hereby consent to our Terms & Conditions.

## Communication Preferences

By registering for an account, You consent to receive electronic communications from the SecretMate.AI relating to Your account. Communications may involve sending emails to Your email address provided during registration or posting communications on the Service. Communications will include notices about Your account (e.g., payment authorizations, change in password or payment method, confirmation emails, and other transactional information) and are part of Your relationship with the SecretMate.AI. You acknowledge that any notices, agreements, disclosures, or other communications that the SecretMate.AI sends You electronically will satisfy any legal communication requirements, including that these communications be in writing. The SecretMate.AI recommends that You keep copies of electronic communications by printing a paper copy or saving an electronic copy. You also consent to receive certain other communications from the SecretMate.AI, including newsletters about new features and content, special offers, promotional announcements, and customer surveys via email or other methods. You acknowledge that communications You receive from the SecretMate.AI may contain sexually explicit material unsuitable for minors. If You no longer want to receive certain non-transactional communications, please review the Privacy Policy regarding opting out of marketing communications.

## Links to Other Websites

This Terms & Conditions applies only to the Services. The Services may contain links to other websites not operated or controlled by SecretMate.AI. We are not responsible for the content, accuracy or opinions expressed in such websites, and such websites are not investigated, monitored or checked for accuracy or completeness by us. Please remember that when You use a link to go from the Services to another website, our Terms & Conditions are no longer in effect. Your browsing and interaction on any other website, including those that have a link on our platform, is subject to that website’s own rules and policies. Such third parties may use their own cookies or other methods to collect information about You.

## Cookies

SecretMate.AI uses "Cookies" to identify the areas of our Service that You have visited. A Cookie is a small piece of data stored on Your computer or mobile device by Your web browser. We use Cookies to enhance the performance and functionality of our Service but are non-essential to their use. However, without these cookies, certain functionality may become unavailable or You would be required to enter Your login details every time You visit the Service as we would not be able to remember that You had logged in previously. Most web browsers can be set to disable the use of Cookies. However, if You disable Cookies, You may not be able to access functionality on our Service correctly or at all. We never place Personally Identifiable Information in Cookies.

## Changes To The Services

You acknowledge and agree that SecretMate.AI may stop (permanently or temporarily) providing the Service (or any features within the Service) to You or to users generally at SecretMate.AI’s sole discretion, without prior notice to You. You may stop using the Service at any time. You do not need to specifically inform SecretMate.AI when You stop using the Service. You acknowledge and agree that if SecretMate.AI disables access to Your account, You may be prevented from accessing the Service, Your account details or any files or other materials which is contained in Your account.

## Updates to Our Service

SecretMate.AI reserves the right to modify, suspend or discontinue, temporarily or permanently, the Service or any service to which it connects, with or without notice and without liability to You.

SecretMate.AI may from time to time provide enhancements or improvements to the features/ functionality of the Service, which may include patches, bug fixes, updates, upgrades and other modifications ("Updates").

Updates may modify or delete certain features and/or functionalities of the Service. You agree that SecretMate.AI has no obligation to (i) provide any Updates, or (ii) continue to provide or enable any particular features and/or functionalities of the Service to You.

You further agree that all Updates will be (i) deemed to constitute an integral part of the Service, and (ii) subject to the terms and conditions of this Agreement.

## Third-Party Services

We may display, include or make available third-party content (including data, information, applications and other products services) or provide links to third-party websites or services ("Third- Party Services").

You acknowledge and agree that SecretMate.AI shall not be responsible for any Third-Party Services, including their accuracy, completeness, timeliness, validity, copyright compliance, legality, decency, quality or any other aspect thereof. SecretMate.AI does not assume and shall not have any liability or responsibility to You or any other person or entity for any Third-Party Services.

Third-Party Services and links thereto are provided solely as a convenience to You and You access and use them entirely at Your own risk and subject to such third parties' terms and conditions.

## Submissions and Privacy

In the event that You submit or post any ideas, creative suggestions, designs, photographs, information, advertisements, data or proposals, including ideas for new or improved products, services, features, technologies or promotions, You expressly agree that such submissions will automatically be treated as non-confidential and non-proprietary and SecretMate.AI will be allowed to use as per these Terms and Conditions without any compensation or credit to You whatsoever. SecretMate.AI and its affiliates shall have no obligations with respect to such submissions or posts and may use the ideas contained in such submissions or posts for any purposes in any medium in perpetuity, including, but not limited to, developing, manufacturing, and marketing products and services using such ideas.

## Promotions

SecretMate.AI may, from time to time, include contests, promotions, sweepstakes, or other activities (“Promotions”) that require You to submit material or information concerning Yourself. Please note that all Promotions may be governed by separate rules that may contain certain eligibility requirements, such as restrictions as to age and geographic location. You are responsible to read all Promotions rules to determine whether or not You are eligible to participate. If You enter any Promotion, You agree to abide by and to comply with all Promotions Rules.

Additional terms and conditions may apply to purchases of goods or services on or through the Services, which terms and conditions are made a part of this Agreement by this reference.

## Term and Termination

This Agreement shall remain in effect until terminated by You or SecretMate.AI.

SecretMate.AI may, in its sole discretion, at any time and for any or no reason, suspend or terminate this Agreement with or without prior notice.

This Agreement will terminate immediately, without prior notice from SecretMate.AI, in the event that You fail to comply with any provision of this Agreement. You may also terminate this Agreement by deleting the Service and all copies thereof from Your computer.

Upon termination of this Agreement, You shall cease all use of the Service and delete all copies of the Service from Your computer.

Termination of this Agreement will not limit any of SecretMate.AI's rights or remedies at law or in equity in case of breach by You (during the term of this Agreement) of any of Your obligations under the present Agreement.

California Residents. If You reside in California, and if You have exercised Your right to delete their information, the SecretMate.AI will be unable to assist You regarding notice of unauthorized use of the Services.

## Copyright Infringement Notice

If You are a copyright owner or such owner’s agent and believe any material on our Service constitutes an infringement on Your copyright, please contact us setting forth the following information: (a) a physical or electronic signature of the copyright owner or a person authorized to act on his behalf; (b) identification of the material that is claimed to be infringing; (c) Your contact information, including Your address, telephone number, and an email; (d) a statement by You that You have a good faith belief that use of the material is not authorized by the copyright owners; and (e) the statement that the information in the notification is accurate, and, under penalty of perjury You are authorized to act on behalf of the owner.

## Indemnification

You agree to indemnify and hold SecretMate.AI and its parents, subsidiaries, affiliates, officers, employees, agents, partners and licensors (if any) harmless from any claim or demand, including reasonable attorneys' fees, due to or arising out of Your: (a) use of the Service; (b) violation of this Agreement or any law or regulation; or (c) violation of any right of a third party.

## No Warranties

The Service is provided to You "AS IS" and "AS AVAILABLE" and with all faults and defects without warranty of any kind. To the maximum extent permitted under applicable law, SecretMate.AI, on its own behalf and on behalf of its affiliates and its and their respective licensors and service providers, expressly disclaims all warranties, whether express, implied, statutory or otherwise, with respect to the Service, including all implied warranties of merchantability, fitness for a particular purpose, title and non-infringement, and warranties that may arise out of course of dealing, course of performance, usage or trade practice. Without limitation to the foregoing, SecretMate.AI provides no warranty or undertaking, and makes no representation of any kind that the Service will meet Your requirements, achieve any intended results, be compatible or work with any other software, websites, systems or services, operate without interruption, meet any performance or reliability standards or be error free or that any errors or defects can or will be corrected.

Without limiting the foregoing, neither SecretMate.AI nor any SecretMate.AI's provider makes any representation or warranty of any kind, express or implied: (i) as to the operation or availability of the Service, or the information, content, and materials or products included thereon; (ii) that the Service will be uninterrupted or error-free; (iii) as to the accuracy, reliability, or currency of any information or content provided through the Service; or (iv) that the Service, its servers, the content, or e-mails sent from or on behalf of SecretMate.AI are free of viruses, scripts, trojan horses, worms, malware, timebombs or other harmful components.

Some jurisdictions do not allow the exclusion of or limitations on implied warranties or the limitations on the applicable statutory rights of a consumer, so some or all of the above exclusions and limitations may not apply to You.

## Exclusion of Damages; Exclusive Remedy and Limitation of Liability

Unless caused by gross negligence or intentional misconduct, the SecretMate.AI, its directors, officers, employees, agents, subsidiaries, affiliates, licensors, content providers, and service providers will not be liable to You for any direct, indirect, special (including so-called consequential damages), statutory, punitive, or exemplary damages arising out of or relating to Your access or Your inability to access the Service or its content. This exclusion applies regardless of the theory of liability and even if You told the SecretMate.AI or it knew or should have known about the possibility of damages.

The SecretMate.AI, its directors, officers, employees, agents, subsidiaries, affiliates, licensors, content providers, and service providers will not be liable to You for any damages for (1) personal injury, (2) pain and suffering, (3) emotional distress, (4) loss of revenue, (5) loss of profits, (6) loss of business or anticipated savings, (7) loss of use, (8) loss of goodwill, (9) loss of data, (10) loss of privacy, or (11) computer failure related to Your access of or Your inability to access the Service or the content. This exclusion applies regardless of the theory of liability and even if You told the SecretMate.AI or it knew or should have known about the possibility of damages.

If You are dissatisfied with the Services or have any other complaint, Your exclusive remedy is to stop using the the Services. The SecretMate.AI's maximum liability to You for any claim will not exceed the greater of $200 and the amount You have paid to the SecretMate.AI for the applicable purchase out of which liability arose, even if that remedy fails of its essential purpose.

Waiver of California Civil Code Section 1542-California Residents Only. For the releases of liability set out in this agreement, You acknowledge that You understand the consequences of entering into the general release and discharge of all known and unknown claims as stated in this agreement and that You are familiar with the provisions of section 1542 of the California Civil Code, which provides that: A general release does not extend to claims that the creditor or releasing party does not know or suspect to exist in his or her favor at the time of executing the release and that, if known by him or her, would have materially affected his or her settlement with the debtor or released party. You waive all rights under section 1542 and any other federal or state statutes or laws of similar effect.

Scope of Disclaimers, Exclusions, and Limitations. The disclaimers, exclusions, and limitations stated in the previous sections apply to the greatest extent allowed by law, but no more. SecretMate.AI does not intend to deprive You of any mandatory protections provided to You by law. Because some jurisdictions may prohibit the disclaimer of some warranties, the exclusion of some damages, or other matters, one or more of the disclaimers, exclusions, or limitations might not apply to You.

Notwithstanding any damages that You might incur, the entire liability of SecretMate.AI and any of its suppliers under any provision of this Agreement and Your exclusive remedy for all of the foregoing shall be limited to the amount actually paid by You for the Service.

To the maximum extent permitted by applicable law, in no event shall SecretMate.AI or its suppliers be liable for any special, incidental, indirect, or consequential damages whatsoever (including, but not limited to, damages for loss of profits, for loss of data or other information, for business interruption, for personal injury, for loss of privacy arising out of or in any way related to the use of or inability to use the Service, third-party software and/or third-party hardware used with the Service, or otherwise in connection with any provision of this Agreement), even if SecretMate.AI or any supplier has been advised of the possibility of such damages and even if the remedy fails of its essential purpose.

Some states/jurisdictions do not allow the exclusion or limitation of incidental or consequential damages, so the above limitation or exclusion may not apply to You.

## Severability

If any provision of this Agreement is held to be unenforceable or invalid, such provision will be changed and interpreted to accomplish the objectives of such provision to the greatest extent possible under applicable law and the remaining provisions will continue in full force and effect.

This Agreement, together with the Privacy Policy and any other legal notices published by SecretMate.AI on the Services, shall constitute the entire agreement between You and SecretMate.AI concerning the Services. If any provision of this Agreement is deemed invalid by a court of competent jurisdiction, the invalidity of such provision shall not affect the validity of the remaining provisions of this Agreement, which shall remain in full force and effect. No waiver of any term of this Agreement shall be deemed a further or continuing waiver of such term or any other term, and SecretMate.AI’s failure to assert any right or provision under this Agreement shall not constitute a waiver of such right or provision. YOU AND SecretMate.AI AGREE THAT ANY CAUSE OF ACTION ARISING OUT OF OR RELATED TO THE SERVICES MUST COMMENCE WITHIN ONE (1) YEAR AFTER THE CAUSE OF ACTION ACCRUES. OTHERWISE, SUCH CAUSE OF ACTION IS PERMANENTLY BARRED.

## Waiver

Except as provided herein, the failure to exercise a right or to require performance of an obligation under this Agreement shall not effect a party's ability to exercise such right or require such performance at any time thereafter nor shall be the waiver of a breach constitute waiver of any subsequent breach.

No failure to exercise, and no delay in exercising, on the part of either party, any right or any power under this Agreement shall operate as a waiver of that right or power. Nor shall any single or partial exercise of any right or power under this Agreement preclude further exercise of that or any other right granted herein. In the event of a conflict between this Agreement and any applicable purchase or other terms, the terms of this Agreement shall govern.

## Amendments to this Agreement

SecretMate.AI reserves the right, at its sole discretion, to modify or replace this Agreement at any time. If a revision is material we will provide at least 30 days' notice prior to any new terms taking effect. What constitutes a material change will be determined at our sole discretion.

By continuing to access or use our Service after any revisions become effective, You agree to be bound by the revised terms. If You do not agree to the new terms, You are no longer authorized to use SecretMate.AI.

# Intellectual Property Rights

## Content You Submit

When You submit content to SecretMate.AI, You are confirming that You either own the content (including all copyrights and rights of publicity) or have obtained all necessary permissions to submit it.

You retain ownership of Your content, but by submitting it, You give SecretMate.AI permission to use it in various ways, such as copying, displaying, selling, distributing, and modifying it, across any medium or technology now known or developed in the future. This permission is nonexclusive, worldwide, royalty-free, fully paid up, transferable, sublicensable, perpetual, and irrevocable. We may also share, sell this permission with others we have contracts with, and disclose the content to third parties if necessary.

We may access, review, edit, and delete Your content at any time and for any reason, especially to improve our services or if we believe the content violates our terms or any laws.

## Chatbots and Generations

When You create a Chatbot using our services, You own that Chatbot. You also own any content (avatar, text, images, audio, or video) generated by Your own interactions with that Chatbot.

By using our services, You grant SecretMate.AI the right to use Your Chatbot and Generations and Chats from that Chatbot in any way, including copying, displaying, selling, distributing, and modifying it, for any purpose, in any form or medium. This permission is nonexclusive, worldwide, royalty-free, fully paid up, transferable, sublicensable, perpetual, and irrevocable.

When You interact with a Chatbot created by SecretMate.AI or another user, the Chatbot itself and other content remain the property of SecretMate.AI or the original creator. You grant SecretMate.AI the same broad rights to use the content generated from these Chats.

While SecretMate.AI has the right to and will use, sell, license the content generated through chats for the proper working of the Service, promotion and this License, SecretMate.AI does NOT own the said Chats and Generations.

## Services Content, Software, and Trademarks

The content and features of SecretMate.AI are protected by intellectual property laws. You agree not to use any automated methods to gather data from our services. If You are blocked from accessing our services, You agree not to attempt to bypass this block.

The name and logos of SecretMate.AI are trademarks of SecretMate.AI. Other trademarks used on our services belong to their respective owners. Using these trademarks without permission is prohibited.

The Service and its entire contents, features and functionality (including but not limited to all information, software, text, displays, images, video and audio, and the design, selection and arrangement thereof), are owned by SecretMate.AI, its licensors or other providers of such material and are protected by Canada and international copyright, trademark, patent, trade secret and other intellectual property or proprietary rights laws. The material may not be copied, modified, reproduced, downloaded or distributed in any way, in whole or in part, without the express prior written permission of SecretMate.AI, unless and except as is expressly provided in these Terms & Conditions. Any unauthorized use of the material is prohibited.

## Third-Party Material

SecretMate.AI is not responsible for content created by third parties, including any errors, omissions, or any resulting loss or damage. AI-generated chats can be unpredictable, and You should evaluate and bear the risks of using any content. If You rely on this content, You do so at Your own risk.

We have the right to refuse or remove any content at our discretion, especially if it violates our terms or is deemed objectionable.

## Legal Compliance and Data Preservation

While we do not offer and disclose content, data and chats without an official request from the authorities, SecretMate.AI may preserve and disclose content and metadata to comply with laws, enforce our terms, respond to claims, or protect the rights and safety of SecretMate.AI, our users, and the public.

These terms are designed to protect both Your rights and the operational needs of SecretMate.AI. You maintain ownership of Your content and generated content, while granting SecretMate.AI broad rights to use it. We set clear guidelines to ensure responsible use of our services and handling of third-party content.

## Agreement to Arbitrate

This section applies to any dispute EXCEPT IT DOESN’T INCLUDE A DISPUTE RELATING TO CLAIMS FOR INJUNCTIVE OR EQUITABLE RELIEF REGARDING THE ENFORCEMENT OR VALIDITY OF YOUR OR SecretMate.AI’s INTELLECTUAL PROPERTY RIGHTS. The term “dispute” means any dispute, action, or other controversy between You and SecretMate.AI concerning the Services or this agreement, whether in contract, warranty, tort, statute, regulation, ordinance, or any other legal or equitable basis. “Dispute” will be given the broadest possible meaning allowable under law.

You agree to an arbitration on an individual basis. In any dispute, neither You nor SecretMate.AI will be entitled to join or consolidate claims by or against other Users in court or in arbitration or otherwise participate in any claim as a class representative, class member, or in a private attorney general capacity. The arbitral tribunal will not consolidate more than one person's claims and will not otherwise preside over any form of a representative or class proceeding. The arbitral tribunal has no power to consider the enforceability of this class arbitration waiver and any challenge to the class arbitration waiver may only be raised in a court of competent jurisdiction.

_Notice of Dispute_

In the event of a dispute, You or SecretMate.AI must give the other a Notice of Dispute, which is a written statement that sets forth the name, address, and contact information of the party giving it, the facts giving rise to the dispute, and the relief requested. You must send any Notice of Dispute via email to: support@secretmate.ai SecretMate.AI will send any Notice of Dispute to You by mail to Your address if we have it, or otherwise to Your email address. You and SecretMate.AI will attempt to resolve any dispute through informal negotiation within sixty (60) days from the date the Notice of Dispute is sent. After sixty (60) days, You or SecretMate.AI may commence arbitration.

_Binding Arbitration_

If You and SecretMate.AI don’t resolve any dispute by informal negotiation, any other effort to resolve the dispute will be conducted exclusively by binding arbitration as described in this section. You are giving up the right to litigate (or participate in as a party or class member) all disputes in court before a judge or jury. The dispute shall be settled by binding arbitration in accordance with the commercial arbitration rules of the ADR Institute of Canada. Either party may seek any interim or preliminary injunctive relief from any court of competent jurisdiction, as necessary to protect the party’s rights or property pending the completion of arbitration. Any and all legal, accounting, and other costs, fees, and expenses incurred by the prevailing party shall be borne by the non-prevailing party.

This section also does not apply to a dispute over a content removal request that is subject to independent review under our Complaint and Content Removal Policy; such a dispute will be resolved as set out in that policy. All other disputes, including any dispute concerning SecretMate.AI's removal or restriction of any content or account, are governed by this section.

## Governing Law and Jurisdiction

Quebec, Canada law governs all adversarial proceedings arising out of this agreement or access or use of the Service. This agreement's predominant purpose is providing services and licensing access to intellectual property and not a "sale of goods." The United Nations Convention on Contracts for the International Sale of Goods will not govern this agreement, the application of which is expressly excluded.

Except for disputes subject to arbitration, all disputes arising out of or relating to the Services or this agreement will be subject to the exclusive jurisdiction and venue of the courts of the court of Montreal, Quebec, Canada. Each party hereby submits to the personal jurisdiction of the Montreal, Quebec, Canada, to resolve all disputes not subject to arbitration. Each party hereby waives any right to seek another forum or venue because of improper or inconvenient forum.

Each party waives its right to a jury trial in proceedings arising out of or relating to this agreement. Either party may enforce this waiver up to and including the first day of trial.

## Miscellaneous

Any waiver of any provision of these Terms & Conditions will be effective only if in writing and signed by an authorized representative of SecretMate.AI. SecretMate.AI operates and controls the SecretMate.AI Service from its offices in Canada. The Service is not intended for distribution to or use by any person or entity in any jurisdiction or country where such distribution or use would be contrary to law or regulation. Accordingly, those persons who choose to access the SecretMate.AI Service from other locations do so on their own initiative and are solely responsible for compliance with local laws, if and to the extent local laws are applicable. These Terms & Conditions (which include and incorporate the SecretMate.AI Privacy Policy) contains the entire understanding, and supersedes all prior understandings, between You and SecretMate.AI concerning its subject matter, and cannot be changed or modified by You. The section headings used in this Agreement are for convenience only and will not be given any legal import.

_Notices_

(a) Notice to SecretMate.AI. You may notify SecretMate.AI by email at support@secretmate.ai unless a specific email address is given for providing notice. SecretMate.AI may change its contact information on one or more occasions by posting the change on the Service. Please check the Service for the most current information for notifying the Company.

(b) Notice to You-Electronic Notice. You consent to receive any notice from SecretMate.AI in electronic form either (1) by email to the last known email address SecretMate.AI has for You or (2) by posting the notice on a place on the Service chosen for this purpose. You state that any email address You gave SecretMate.AI for contacting You is a valid email address for receiving notice.

_Force Majeure_

SecretMate.AI is not responsible for any failure to perform if unforeseen circumstances or causes beyond its reasonable control delays or continues to delay its performance, including (a) acts of God, including fire, flood, earthquakes, hurricanes, tropical storms, or other natural disasters; (b) war, riot, arson, embargoes, acts of civil or military authority, or terrorism; (c) fiber cuts; (d) strikes or shortages in transportation, facilities, fuel, energy, labor, or materials; (e) failure of the telecommunications or information services infrastructure; and (f) hacking, SPAM, or any failure of a computer, server, network, or software.

_No Third-Party Beneficiaries_

Except for the Indemnified Parties, who are third-party beneficiaries of this agreement, this agreement does not, and the parties do not intend it to, confer any rights or remedies on any person other than the parties to this agreement.

_Relationship of the Parties_

This agreement does not, and the parties do not intend it to, create a partnership, joint venture, agency, franchise, or employment relationship between the parties and the parties expressly disclaim the existence of any of these relationships between them. Neither party is the agent for the other, and neither party may bind the other on any agreement with a third party.

_Binding Effect_

This agreement benefits and binds the parties and their respective heirs, successors, and permitted assigns.

_Electronic Communications Not Private_

SecretMate.AI does not provide facilities for sending or receiving confidential electronic communications. You should consider all messages sent to SecretMate.AI or from SecretMate.AI as open communications readily accessible to the public. You should not use the Service to send or receive messages that You only intend the sender and named recipients to read. Users or operators of the Service may read all messages You send to the Service regardless of whether they are intended recipients.

_Electronic Signatures_

Any affirmation, assent, or agreement You send through the Service will bind You. You acknowledge that when You click on an "I agree," "I consent," or other similarly worded "button" or entry field with Your mouse, keystroke, or other device, Your agreement or consent will be legally binding and enforceable and the legal equivalent of Your handwritten signature.

_Good standing_
Users who want to gain access to the members-only area of the Service must be a member in good standing. SecretMate.AI posts the current Fees for the Service on the registration page. SecretMate.AI may change the Fees at any time. Users may contact SecretMate.AI at support@secretmate.ai to resolve any billing disputes or to receive further information about the Service.

_Consumer Rights Information-California Residents Only_

In compliance with section 1789 of the California Civil Code, please note the following:

NextDay AI Incorporated. 4388 Saint-Denis, suite 200, Montreal, Quebec, H2J2L1, Canada

support@secretmate.ai // 514-286-0020

Complaints-California Residents Only. 
You may contact in writing the Complaint Assistance Unit of the Division of Consumer Services of the Department of Consumer Affairs at 1020 North Street, #501, Sacramento, California 95814, or by telephone at +1 (916) 445-1254.

## Prohibited Content
You may not create, generate, upload, request, share, or otherwise make available through the Service any content that is illegal or that violates our Community Guidelines. Prohibited content includes, but is not limited to:

- content that depicts, sexualizes, or otherwise involves minors, including AI-generated or fictional depictions of minors;

- real photographs or AI-generated portraits that depict or resemble actual individuals, regardless of whether those individuals are public or private. AI-generated, edited or modified photographs of real people, including composites, morphs, or deepfakes;

- content that depicts or sexualizes a real, identifiable person in sexual or intimate content, including AI-generated, edited, or deepfake depictions;

- non-consensual sexual activity, or sexual activity involving any person who is unable to give consent;

- content depicting incest or suggesting incestuous relationships;

- bestiality or acts involving animals in a sexual context;

- sexual violence, including rape or the depiction of sexual assault;

- sexual content depicting persons who are intoxicated, drugged, or otherwise incapacitated;

- hate speech, discrimination or hostility towards any race, religion, gender, nationality, or sexual orientation.

This list is not exhaustive. SecretMate.AI may remove any content that violates this policy or that it otherwise considers objectionable, and may suspend or terminate the account of any user responsible. Further detail is set out in our Community Guidelines.

## Human Trafficking, Sexual Exploitation and Related Offenses

SecretMate.AI maintains a zero-tolerance policy toward human trafficking, sex trafficking, and the commercial sexual exploitation of any person. SecretMate.AI does not permit the Service to be used in any manner that is associated with, assists, or facilitates human trafficking, sex trafficking, prostitution, or any related exploitation. All persons depicted in content on the Service must be adults, and all such content must be consensual. Any content found to violate this policy will be removed, and SecretMate.AI may suspend or terminate the account of any responsible user without notice. Suspected violations may be reported to law enforcement and the appropriate authorities as described under "Law Enforcement" below.

## Law Enforcement

Where SecretMate.AI becomes aware of apparent child sexual abuse material (CSAM) — including AI-generated or computer-generated depictions of minors — or other apparent child sexual exploitation, it reports such material to the appropriate authorities and child protection organizations as required by applicable law. Suspected violations regarding human trafficking, sex trafficking, and the commercial sexual exploitation of any person may also be reported to appropriate authorities.

SecretMate.AI otherwise cooperates with law enforcement and responds to valid legal process, and may report conduct that poses an imminent threat to the safety of any person. Law enforcement officials may contact SecretMate.AI at support@secretmate.ai to submit a request or report. As described under "Legal Compliance and Data Preservation" above, SecretMate.AI may preserve and disclose content and metadata to comply with applicable law, respond to valid legal requests, and protect the rights and safety of SecretMate.AI, its users, and the public.

## Complaint and Content Removal Policy

SecretMate.AI operates a [Complaint and Content Removal Policy](/complaint), which is incorporated into these Terms & Conditions by reference. It describes how to report content or conduct that may be illegal or otherwise violate this agreement, how content removal requests and appeals are handled, and how certain content removal disagreements are resolved by independent review. You state that You will not make any complaint or request that is wholly unjustified, abusive, or made in bad faith. If SecretMate.AI determines that You have breached this warranty, SecretMate.AI may suspend or terminate Your account.

## Your Comments and Concerns.

The Service is operated by NextDay AI Incorporated. You should direct all other feedback, comments, requests for technical support, and other communications relating to the Service to us at support@secretmate.ai.

## Child Sexual Abuse

All abuse notices, including alleged child sexual abuse material (CSAM), should be directed to support@secretmate.ai.

## Entire Agreement

The Agreement constitutes the entire agreement between You and SecretMate.AI regarding Your use of the Service and supersedes all prior and contemporaneous written or oral agreements between You and SecretMate.AI.

You may be subject to additional terms and conditions that apply when You use or purchase other SecretMate.AI's services, which SecretMate.AI will provide to You at the time of such use or purchase.

## Contact Us

Don't hesitate to contact us if You have any questions.

Via Email: support@secretmate.ai
`,ge=`# Terms and Conditions

Updated at July 23, 2026

## General Terms and Disclaimer

By accessing and using SpicyChat.AI, You confirm that You are in agreement with and bound by the terms of service contained in the Terms & Conditions outlined below. These terms apply to the entire Service and any email or other type of communication between You and SpicyChat.AI.

Under no circumstances shall SpicyChat.AI team be liable for any direct, indirect, special, incidental or consequential damages, including, but not limited to, loss of data or profit, arising out of the use, or the inability to use, the materials on this site, even if SpicyChat.AI team or an authorized representative has been advised of the possibility of such damages. SpicyChat.AI is not responsible for any content, code or any other imprecision. If Your use of materials from this site results in the need for servicing, repair or correction of equipment or data, You assume any costs thereof.

SpicyChat.AI will not be responsible for any outcome that may occur during the course of usage of our resources. We reserve the rights to change prices and revise the resources usage policy at any moment.

SpicyChat.AI is a distributor and not a publisher of the content supplied by third parties; as such, SpicyChat.AI exercises no editorial control over such content and makes no warranty or representation as to the accuracy, reliability or currency of any information, content, service or merchandise provided through or accessible via the SpicyChat.AI Service.

SpicyChat.AI is not responsible for content created by third parties, including any errors, omissions, or any resulting loss or damage. AI-generated chats can be unpredictable, and You should evaluate and bear the risks of using any content. If You rely on this content, You do so at Your own risk.

## License

SpicyChat.AI grants You a revocable, non-exclusive, non-transferable, limited license to use the Service strictly in accordance with the terms of this Agreement and the Community Guidelines (the “License”).

These Terms & Conditions are a contract between You and SpicyChat.AI (referred to in these Terms & Conditions as "SpicyChat.AI", "us", "we" or "our"), the provider of the SpicyChat.AI Website and App (which are collectively referred to in these Terms & Conditions as the "Service"). SpicyChat.AI is owned and operated by NextDay AI Incorporated (based in Montreal, Qc, Canada), and its fully owned subsidiaries and agent i) NexDay AI USA Inc (based in Delaware, USA) and ii) NextDay AI EU Ltd (based in Cyprus).

You agree to be bound by these Terms & Conditions. If You do not agree to these Terms & Conditions, please do not use the SpicyChat.AI Service. In these Terms & Conditions, "You" refers both to You as an individual and to the entity You represent. If You violate any of these Terms & Conditions, we reserve the right to cancel Your account or block access to Your account without notice.

## Definitions and key terms

To help explain things as clearly as possible in this Terms & Conditions, every time any of these terms are referenced, are strictly defined as:

- **App**: SpicyChat.AI’s mobile applications allowing You to gain access to use the License and access SpicyChat.AI’s Service.

- **Chat**: an interactive exchange of messages between You and a Chatbot on SpicyChat.AI, where You input commands, and the Chatbot generates responses.

- **Chatbot(s)**: an AI character created by using the Services, allowing Chat conversations powered by SpicyChat.AI technologies using varied AI Models, including but not limited to Large Language Models. The Chats, avatars and conversations are fictional and shouldn’t be taken as real life situations and advice.

- **Cookie**: small amount of data generated by a website and saved by Your web browser. It is used to identify Your browser, provide analytics, remember information about You such as Your language preference or login information.

- **Community Guidelines**: refers to the Community Guidelines of the Service, including the guidance to create, interact and use the License in regards to chatbots.

- **Company**: when this terms mention “Company,” “we,” “us,” or “our,” it refers to SpicyChat.AI, (Corporate Office), that is responsible for Your information under this Terms & Conditions.

- **Country**: where SpicyChat.AI or the owners/founders of SpicyChat.AI are based, in this case is Canada.

- **Device**: any internet connected device such as a phone, tablet, computer or any other device that can be used to visit SpicyChat.AI and use the services.

- **Generations**: refers to the individual outputs or responses that the Chabots produces based on the input it receives from the use, such as a text response, an image, or another form of output.

- **Service**: refers to the service provided by SpicyChat.AI through providing a License for the personal use of the Website and/or the App.

- **Third-party service**: refers to advertisers, contest sponsors, promotional and marketing partners, and others who provide our content or whose products or services we think may interest You.

- **Website**: SpicyChat.AI’s website (located at SpicyChat.AI) allowing You to gain access to use the License and access SpicyChat.AI’s Service.

- **You/Your**: a person or entity that is registered and/or visiting with SpicyChat.AI to use the Services.

## Restrictions

You agree not to, and You will not permit others to:
Provide a license, sell, rent, lease, assign, distribute, transmit, host, outsource, disclose or otherwise commercially exploit the Service or make the platform available to any third party.

Modify, make derivative works of, disassemble, decrypt, reverse compile or reverse engineer any part of the Service and its associated technologies.

Remove, alter or obscure any proprietary notice (including any notice of copyright or trademark) of SpicyChat.AI or its affiliates, partners, suppliers or the licensors of the Service.

## Payment

SpicyChat.AI uses third party solutions to process payments for subscriptions. We work with known providers who offer high quality security infrastructure to protect financial information. We work with them to implement all reasonable steps to prioritize the security of Your personal and payment information.

If You register to any of our recurring payment plans, You agree to pay all fees or charges to Your account for the Service in accordance with the fees, charges and billing terms in effect at the time that each fee or charge is due and payable. Unless otherwise indicated in an order form, You must provide SpicyChat.AI with a valid credit card (Visa, MasterCard, Discover, Amex) or any other issuer accepted by us (“Payment Provider”) as a condition to signing up for one of our paid subscription plans. Your Payment Provider agreement governs Your use of the designated credit card account, and You must refer to that agreement and not these Terms to determine Your rights and liabilities with respect to Your Payment Provider. By providing SpicyChat.AI with Your credit card number and associated payment information, You agree that SpicyChat.AI is authorized to verify information immediately, and subsequently invoice Your account for all fees and charges due and payable to SpicyChat.AI hereunder and that no additional notice or consent is required. You agree to immediately notify SpicyChat.AI of any change in Your billing address or the credit card used for payment hereunder. SpicyChat.AI reserves the right at any time to change its prices and billing methods, either immediately upon posting on our Website or App or by e-mail delivery to You.

Any attorney fees, court costs, or other costs incurred in collection of delinquent undisputed amounts shall be the responsibility of and paid for by You.

By accessing, using, or visiting the Service, any of its Content, functionalities, and services, You signify Your agreement to these Terms and Conditions including its policies and related guidelines (for instance, Community Guidelines), and our Privacy Policy, and incorporated herein by reference.

You are responsible for any third-party fees that You may incur when using the Service.

## Taxes

Value-Added Tax or VAT, sales tax or other excise tax may be included in, or added to, the price for Service made available to You for this Service depending on Your country, state, territory, city, or on other applicable local regulations. Tax rates may vary accordingly.

In the event the SpicyChat.AI Service becomes taxable in Your jurisdiction during an ongoing subscription, You agree SpicyChat.AI is allowed to change the total amount of the Payment that You owe for Your subscription, so that it covers the original amount of Your chosen subscription, plus the appropriate taxes as required by tax authorities.

## Data Accessibility and Retention

At SpicyChat.AI, we take the privacy and security of Your personal information and chats seriously. Our commitment to protecting Your data is reflected in our internal policies and procedures.

_Employee and Contractor Access:_

Our employees and contractors strictly adhere to SpicyChat.AI’s internal policy, which prohibits unauthorized access to users' personal information and chats.

All employees and contractors are required to sign a data protection agreement, ensuring they understand and commit to these stringent privacy measures.

_Continuous Improvement in Data Protection:_

We continuously enhance our data protection strategies, including implementing advanced encryption techniques and anonymization processes where appropriate.

Our security protocols are regularly reviewed and updated to safeguard against emerging threats and to maintain the highest standards of data protection.

_Data Retention Policy:_

SpicyChat.AI retains personal information and chats for as long as necessary to provide our services, comply with legal obligations, resolve disputes, and enforce our agreements.

Once personal data is no longer needed for these purposes, we securely delete or anonymize it to prevent unauthorized access and ensure Your privacy. SpicyChat.AI reserves the right to change its Data Retention Policy at any time, including the right to delete the Generations and Chat content without notice.

Users have the right to request the deletion of their personal data and chat history, subject to any legal obligations that may require us to retain certain information for a specified period.

By using SpicyChat.AI, You trust us with Your data, and we are committed to honoring that trust with the utmost integrity and care.

## Refund Policy

Thanks for shopping at SpicyChat.AI. We appreciate the fact that You like to buy the stuff we build. We also want to make sure You have a rewarding experience while You’re exploring, evaluating, and purchasing our products.

By placing an order or making a purchase at SpicyChat.AI, You agree to the terms along with SpicyChat.AI’s Refund Policy.

If, for any reason, You are not completely satisfied with any good or service that we provide, don't hesitate to contact us and we will discuss any of the issues You are going through with our product.

## Your Suggestions

Any feedback, comments, ideas, improvements or suggestions (collectively, "Suggestions") provided by You to SpicyChat.AI with respect to the Service shall remain the sole and exclusive property of SpicyChat.AI.

SpicyChat.AI shall be free to use, copy, modify, publish, or redistribute the Suggestions for any purpose and in any way without any credit or any compensation to You.

## Your Consent

We've updated our Terms & Conditions to provide You with complete transparency into what is being set when You visit our site and how it's being used. By using our Service, registering an account, or making a purchase, You hereby consent to our Terms & Conditions.

## Communication Preferences

By registering for an account, You consent to receive electronic communications from the SpicyChat.AI relating to Your account. Communications may involve sending emails to Your email address provided during registration or posting communications on the Service. Communications will include notices about Your account (e.g., payment authorizations, change in password or payment method, confirmation emails, and other transactional information) and are part of Your relationship with the SpicyChat.AI. You acknowledge that any notices, agreements, disclosures, or other communications that the SpicyChat.AI sends You electronically will satisfy any legal communication requirements, including that these communications be in writing. The SpicyChat.AI recommends that You keep copies of electronic communications by printing a paper copy or saving an electronic copy. You also consent to receive certain other communications from the SpicyChat.AI, including newsletters about new features and content, special offers, promotional announcements, and customer surveys via email or other methods. You acknowledge that communications You receive from the SpicyChat.AI may contain sexually explicit material unsuitable for minors. If You no longer want to receive certain non-transactional communications, please review the Privacy Policy regarding opting out of marketing communications.

## Links to Other Websites

This Terms & Conditions applies only to the Services. The Services may contain links to other websites not operated or controlled by SpicyChat.AI. We are not responsible for the content, accuracy or opinions expressed in such websites, and such websites are not investigated, monitored or checked for accuracy or completeness by us. Please remember that when You use a link to go from the Services to another website, our Terms & Conditions are no longer in effect. Your browsing and interaction on any other website, including those that have a link on our platform, is subject to that website’s own rules and policies. Such third parties may use their own cookies or other methods to collect information about You.

## Cookies

SpicyChat.AI uses "Cookies" to identify the areas of our Service that You have visited. A Cookie is a small piece of data stored on Your computer or mobile device by Your web browser. We use Cookies to enhance the performance and functionality of our Service but are non-essential to their use. However, without these cookies, certain functionality may become unavailable or You would be required to enter Your login details every time You visit the Service as we would not be able to remember that You had logged in previously. Most web browsers can be set to disable the use of Cookies. However, if You disable Cookies, You may not be able to access functionality on our Service correctly or at all. We never place Personally Identifiable Information in Cookies.

## Changes To The Services

You acknowledge and agree that SpicyChat.AI may stop (permanently or temporarily) providing the Service (or any features within the Service) to You or to users generally at SpicyChat.AI’s sole discretion, without prior notice to You. You may stop using the Service at any time. You do not need to specifically inform SpicyChat.AI when You stop using the Service. You acknowledge and agree that if SpicyChat.AI disables access to Your account, You may be prevented from accessing the Service, Your account details or any files or other materials which is contained in Your account.

## Updates to Our Service

SpicyChat.AI reserves the right to modify, suspend or discontinue, temporarily or permanently, the Service or any service to which it connects, with or without notice and without liability to You.

SpicyChat.AI may from time to time provide enhancements or improvements to the features/ functionality of the Service, which may include patches, bug fixes, updates, upgrades and other modifications ("Updates").

Updates may modify or delete certain features and/or functionalities of the Service. You agree that SpicyChat.AI has no obligation to (i) provide any Updates, or (ii) continue to provide or enable any particular features and/or functionalities of the Service to You.

You further agree that all Updates will be (i) deemed to constitute an integral part of the Service, and (ii) subject to the terms and conditions of this Agreement.

## Third-Party Services

We may display, include or make available third-party content (including data, information, applications and other products services) or provide links to third-party websites or services ("Third- Party Services").

You acknowledge and agree that SpicyChat.AI shall not be responsible for any Third-Party Services, including their accuracy, completeness, timeliness, validity, copyright compliance, legality, decency, quality or any other aspect thereof. SpicyChat.AI does not assume and shall not have any liability or responsibility to You or any other person or entity for any Third-Party Services.

Third-Party Services and links thereto are provided solely as a convenience to You and You access and use them entirely at Your own risk and subject to such third parties' terms and conditions.

## Submissions and Privacy

In the event that You submit or post any ideas, creative suggestions, designs, photographs, information, advertisements, data or proposals, including ideas for new or improved products, services, features, technologies or promotions, You expressly agree that such submissions will automatically be treated as non-confidential and non-proprietary and SpicyChat.AI will be allowed to use as per these Terms and Conditions without any compensation or credit to You whatsoever. SpicyChat.AI and its affiliates shall have no obligations with respect to such submissions or posts and may use the ideas contained in such submissions or posts for any purposes in any medium in perpetuity, including, but not limited to, developing, manufacturing, and marketing products and services using such ideas.

## Promotions

SpicyChat.AI may, from time to time, include contests, promotions, sweepstakes, or other activities (“Promotions”) that require You to submit material or information concerning Yourself. Please note that all Promotions may be governed by separate rules that may contain certain eligibility requirements, such as restrictions as to age and geographic location. You are responsible to read all Promotions rules to determine whether or not You are eligible to participate. If You enter any Promotion, You agree to abide by and to comply with all Promotions Rules.

Additional terms and conditions may apply to purchases of goods or services on or through the Services, which terms and conditions are made a part of this Agreement by this reference.

## Term and Termination

This Agreement shall remain in effect until terminated by You or SpicyChat.AI.

SpicyChat.AI may, in its sole discretion, at any time and for any or no reason, suspend or terminate this Agreement with or without prior notice.

This Agreement will terminate immediately, without prior notice from SpicyChat.AI, in the event that You fail to comply with any provision of this Agreement. You may also terminate this Agreement by deleting the Service and all copies thereof from Your computer.

Upon termination of this Agreement, You shall cease all use of the Service and delete all copies of the Service from Your computer.

Termination of this Agreement will not limit any of SpicyChat.AI's rights or remedies at law or in equity in case of breach by You (during the term of this Agreement) of any of Your obligations under the present Agreement.

California Residents. If You reside in California, and if You have exercised Your right to delete their information, the SpicyChat.AI will be unable to assist You regarding notice of unauthorized use of the Services.

## Copyright Infringement Notice

If You are a copyright owner or such owner’s agent and believe any material on our Service constitutes an infringement on Your copyright, please contact us setting forth the following information: (a) a physical or electronic signature of the copyright owner or a person authorized to act on his behalf; (b) identification of the material that is claimed to be infringing; (c) Your contact information, including Your address, telephone number, and an email; (d) a statement by You that You have a good faith belief that use of the material is not authorized by the copyright owners; and (e) the statement that the information in the notification is accurate, and, under penalty of perjury You are authorized to act on behalf of the owner.

## Indemnification

You agree to indemnify and hold SpicyChat.AI and its parents, subsidiaries, affiliates, officers, employees, agents, partners and licensors (if any) harmless from any claim or demand, including reasonable attorneys' fees, due to or arising out of Your: (a) use of the Service; (b) violation of this Agreement or any law or regulation; or (c) violation of any right of a third party.

## No Warranties

The Service is provided to You "AS IS" and "AS AVAILABLE" and with all faults and defects without warranty of any kind. To the maximum extent permitted under applicable law, SpicyChat.AI, on its own behalf and on behalf of its affiliates and its and their respective licensors and service providers, expressly disclaims all warranties, whether express, implied, statutory or otherwise, with respect to the Service, including all implied warranties of merchantability, fitness for a particular purpose, title and non-infringement, and warranties that may arise out of course of dealing, course of performance, usage or trade practice. Without limitation to the foregoing, SpicyChat.AI provides no warranty or undertaking, and makes no representation of any kind that the Service will meet Your requirements, achieve any intended results, be compatible or work with any other software, websites, systems or services, operate without interruption, meet any performance or reliability standards or be error free or that any errors or defects can or will be corrected.

Without limiting the foregoing, neither SpicyChat.AI nor any SpicyChat.AI's provider makes any representation or warranty of any kind, express or implied: (i) as to the operation or availability of the Service, or the information, content, and materials or products included thereon; (ii) that the Service will be uninterrupted or error-free; (iii) as to the accuracy, reliability, or currency of any information or content provided through the Service; or (iv) that the Service, its servers, the content, or e-mails sent from or on behalf of SpicyChat.AI are free of viruses, scripts, trojan horses, worms, malware, timebombs or other harmful components.

Some jurisdictions do not allow the exclusion of or limitations on implied warranties or the limitations on the applicable statutory rights of a consumer, so some or all of the above exclusions and limitations may not apply to You.

## Exclusion of Damages; Exclusive Remedy and Limitation of Liability

Unless caused by gross negligence or intentional misconduct, the SpicyChat.AI, its directors, officers, employees, agents, subsidiaries, affiliates, licensors, content providers, and service providers will not be liable to You for any direct, indirect, special (including so-called consequential damages), statutory, punitive, or exemplary damages arising out of or relating to Your access or Your inability to access the Service or its content. This exclusion applies regardless of the theory of liability and even if You told the SpicyChat.AI or it knew or should have known about the possibility of damages.

The SpicyChat.AI, its directors, officers, employees, agents, subsidiaries, affiliates, licensors, content providers, and service providers will not be liable to You for any damages for (1) personal injury, (2) pain and suffering, (3) emotional distress, (4) loss of revenue, (5) loss of profits, (6) loss of business or anticipated savings, (7) loss of use, (8) loss of goodwill, (9) loss of data, (10) loss of privacy, or (11) computer failure related to Your access of or Your inability to access the Service or the content. This exclusion applies regardless of the theory of liability and even if You told the SpicyChat.AI or it knew or should have known about the possibility of damages.

If You are dissatisfied with the Services or have any other complaint, Your exclusive remedy is to stop using the the Services. The SpicyChat.AI's maximum liability to You for any claim will not exceed the greater of $200 and the amount You have paid to the SpicyChat.AI for the applicable purchase out of which liability arose, even if that remedy fails of its essential purpose.

Waiver of California Civil Code Section 1542-California Residents Only. For the releases of liability set out in this agreement, You acknowledge that You understand the consequences of entering into the general release and discharge of all known and unknown claims as stated in this agreement and that You are familiar with the provisions of section 1542 of the California Civil Code, which provides that: A general release does not extend to claims that the creditor or releasing party does not know or suspect to exist in his or her favor at the time of executing the release and that, if known by him or her, would have materially affected his or her settlement with the debtor or released party. You waive all rights under section 1542 and any other federal or state statutes or laws of similar effect.

Scope of Disclaimers, Exclusions, and Limitations. The disclaimers, exclusions, and limitations stated in the previous sections apply to the greatest extent allowed by law, but no more. SpicyChat.AI does not intend to deprive You of any mandatory protections provided to You by law. Because some jurisdictions may prohibit the disclaimer of some warranties, the exclusion of some damages, or other matters, one or more of the disclaimers, exclusions, or limitations might not apply to You.

Notwithstanding any damages that You might incur, the entire liability of SpicyChat.AI and any of its suppliers under any provision of this Agreement and Your exclusive remedy for all of the foregoing shall be limited to the amount actually paid by You for the Service.

To the maximum extent permitted by applicable law, in no event shall SpicyChat.AI or its suppliers be liable for any special, incidental, indirect, or consequential damages whatsoever (including, but not limited to, damages for loss of profits, for loss of data or other information, for business interruption, for personal injury, for loss of privacy arising out of or in any way related to the use of or inability to use the Service, third-party software and/or third-party hardware used with the Service, or otherwise in connection with any provision of this Agreement), even if SpicyChat.AI or any supplier has been advised of the possibility of such damages and even if the remedy fails of its essential purpose.

Some states/jurisdictions do not allow the exclusion or limitation of incidental or consequential damages, so the above limitation or exclusion may not apply to You.

## Severability

If any provision of this Agreement is held to be unenforceable or invalid, such provision will be changed and interpreted to accomplish the objectives of such provision to the greatest extent possible under applicable law and the remaining provisions will continue in full force and effect.

This Agreement, together with the Privacy Policy and any other legal notices published by SpicyChat.AI on the Services, shall constitute the entire agreement between You and SpicyChat.AI concerning the Services. If any provision of this Agreement is deemed invalid by a court of competent jurisdiction, the invalidity of such provision shall not affect the validity of the remaining provisions of this Agreement, which shall remain in full force and effect. No waiver of any term of this Agreement shall be deemed a further or continuing waiver of such term or any other term, and SpicyChat.AI’s failure to assert any right or provision under this Agreement shall not constitute a waiver of such right or provision. YOU AND SpicyChat.AI AGREE THAT ANY CAUSE OF ACTION ARISING OUT OF OR RELATED TO THE SERVICES MUST COMMENCE WITHIN ONE (1) YEAR AFTER THE CAUSE OF ACTION ACCRUES. OTHERWISE, SUCH CAUSE OF ACTION IS PERMANENTLY BARRED.

## Waiver

Except as provided herein, the failure to exercise a right or to require performance of an obligation under this Agreement shall not effect a party's ability to exercise such right or require such performance at any time thereafter nor shall be the waiver of a breach constitute waiver of any subsequent breach.

No failure to exercise, and no delay in exercising, on the part of either party, any right or any power under this Agreement shall operate as a waiver of that right or power. Nor shall any single or partial exercise of any right or power under this Agreement preclude further exercise of that or any other right granted herein. In the event of a conflict between this Agreement and any applicable purchase or other terms, the terms of this Agreement shall govern.

## Amendments to this Agreement

SpicyChat.AI reserves the right, at its sole discretion, to modify or replace this Agreement at any time. If a revision is material we will provide at least 30 days' notice prior to any new terms taking effect. What constitutes a material change will be determined at our sole discretion.

By continuing to access or use our Service after any revisions become effective, You agree to be bound by the revised terms. If You do not agree to the new terms, You are no longer authorized to use SpicyChat.AI.

# Intellectual Property Rights

## Content You Submit

When You submit content to SpicyChat.AI, You are confirming that You either own the content (including all copyrights and rights of publicity) or have obtained all necessary permissions to submit it.

You retain ownership of Your content, but by submitting it, You give SpicyChat.AI permission to use it in various ways, such as copying, displaying, selling, distributing, and modifying it, across any medium or technology now known or developed in the future. This permission is nonexclusive, worldwide, royalty-free, fully paid up, transferable, sublicensable, perpetual, and irrevocable. We may also share, sell this permission with others we have contracts with, and disclose the content to third parties if necessary.

We may access, review, edit, and delete Your content at any time and for any reason, especially to improve our services or if we believe the content violates our terms or any laws.

## Chatbots and Generations

When You create a Chatbot using our services, You own that Chatbot. You also own any content (avatar, text, images, audio, or video) generated by Your own interactions with that Chatbot.

By using our services, You grant SpicyChat.AI the right to use Your Chatbot and Generations and Chats from that Chatbot in any way, including copying, displaying, selling, distributing, and modifying it, for any purpose, in any form or medium. This permission is nonexclusive, worldwide, royalty-free, fully paid up, transferable, sublicensable, perpetual, and irrevocable.

When You interact with a Chatbot created by SpicyChat.AI or another user, the Chatbot itself and other content remain the property of SpicyChat.AI or the original creator. You grant SpicyChat.AI the same broad rights to use the content generated from these Chats.

While SpicyChat.AI has the right to and will use, sell, license the content generated through chats for the proper working of the Service, promotion and this License, SpicyChat.AI does NOT own the said Chats and Generations.

## Services Content, Software, and Trademarks

The content and features of SpicyChat.AI are protected by intellectual property laws. You agree not to use any automated methods to gather data from our services. If You are blocked from accessing our services, You agree not to attempt to bypass this block.

The name and logos of SpicyChat.AI are trademarks of SpicyChat.AI. Other trademarks used on our services belong to their respective owners. Using these trademarks without permission is prohibited.

The Service and its entire contents, features and functionality (including but not limited to all information, software, text, displays, images, video and audio, and the design, selection and arrangement thereof), are owned by SpicyChat.AI, its licensors or other providers of such material and are protected by Canada and international copyright, trademark, patent, trade secret and other intellectual property or proprietary rights laws. The material may not be copied, modified, reproduced, downloaded or distributed in any way, in whole or in part, without the express prior written permission of SpicyChat.AI, unless and except as is expressly provided in these Terms & Conditions. Any unauthorized use of the material is prohibited.

## Third-Party Material

SpicyChat.AI is not responsible for content created by third parties, including any errors, omissions, or any resulting loss or damage. AI-generated chats can be unpredictable, and You should evaluate and bear the risks of using any content. If You rely on this content, You do so at Your own risk.

We have the right to refuse or remove any content at our discretion, especially if it violates our terms or is deemed objectionable.

## Legal Compliance and Data Preservation

While we do not offer and disclose content, data and chats without an official request from the authorities, SpicyChat.AI may preserve and disclose content and metadata to comply with laws, enforce our terms, respond to claims, or protect the rights and safety of SpicyChat.AI, our users, and the public.

These terms are designed to protect both Your rights and the operational needs of SpicyChat.AI. You maintain ownership of Your content and generated content, while granting SpicyChat.AI broad rights to use it. We set clear guidelines to ensure responsible use of our services and handling of third-party content.

## Agreement to Arbitrate

This section applies to any dispute EXCEPT IT DOESN’T INCLUDE A DISPUTE RELATING TO CLAIMS FOR INJUNCTIVE OR EQUITABLE RELIEF REGARDING THE ENFORCEMENT OR VALIDITY OF YOUR OR SpicyChat.AI’s INTELLECTUAL PROPERTY RIGHTS. The term “dispute” means any dispute, action, or other controversy between You and SpicyChat.AI concerning the Services or this agreement, whether in contract, warranty, tort, statute, regulation, ordinance, or any other legal or equitable basis. “Dispute” will be given the broadest possible meaning allowable under law.

You agree to an arbitration on an individual basis. In any dispute, neither You nor SpicyChat.AI will be entitled to join or consolidate claims by or against other Users in court or in arbitration or otherwise participate in any claim as a class representative, class member, or in a private attorney general capacity. The arbitral tribunal will not consolidate more than one person's claims and will not otherwise preside over any form of a representative or class proceeding. The arbitral tribunal has no power to consider the enforceability of this class arbitration waiver and any challenge to the class arbitration waiver may only be raised in a court of competent jurisdiction.

_Notice of Dispute_

In the event of a dispute, You or SpicyChat.AI must give the other a Notice of Dispute, which is a written statement that sets forth the name, address, and contact information of the party giving it, the facts giving rise to the dispute, and the relief requested. You must send any Notice of Dispute via email to: support@spicychat.ai SpicyChat.AI will send any Notice of Dispute to You by mail to Your address if we have it, or otherwise to Your email address. You and SpicyChat.AI will attempt to resolve any dispute through informal negotiation within sixty (60) days from the date the Notice of Dispute is sent. After sixty (60) days, You or SpicyChat.AI may commence arbitration.

_Binding Arbitration_

If You and SpicyChat.AI don’t resolve any dispute by informal negotiation, any other effort to resolve the dispute will be conducted exclusively by binding arbitration as described in this section. You are giving up the right to litigate (or participate in as a party or class member) all disputes in court before a judge or jury. The dispute shall be settled by binding arbitration in accordance with the commercial arbitration rules of the ADR Institute of Canada. Either party may seek any interim or preliminary injunctive relief from any court of competent jurisdiction, as necessary to protect the party’s rights or property pending the completion of arbitration. Any and all legal, accounting, and other costs, fees, and expenses incurred by the prevailing party shall be borne by the non-prevailing party.

This section also does not apply to a dispute over a content removal request that is subject to independent review under our Complaint and Content Removal Policy; such a dispute will be resolved as set out in that policy. All other disputes, including any dispute concerning SpicyChat.AI's removal or restriction of any content or account, are governed by this section.

## Governing Law and Jurisdiction

Quebec, Canada law governs all adversarial proceedings arising out of this agreement or access or use of the Service. This agreement's predominant purpose is providing services and licensing access to intellectual property and not a "sale of goods." The United Nations Convention on Contracts for the International Sale of Goods will not govern this agreement, the application of which is expressly excluded.

Except for disputes subject to arbitration, all disputes arising out of or relating to the Services or this agreement will be subject to the exclusive jurisdiction and venue of the courts of the court of Montreal, Quebec, Canada. Each party hereby submits to the personal jurisdiction of the Montreal, Quebec, Canada, to resolve all disputes not subject to arbitration. Each party hereby waives any right to seek another forum or venue because of improper or inconvenient forum.

Each party waives its right to a jury trial in proceedings arising out of or relating to this agreement. Either party may enforce this waiver up to and including the first day of trial.

## Miscellaneous

Any waiver of any provision of these Terms & Conditions will be effective only if in writing and signed by an authorized representative of SpicyChat.AI. SpicyChat.AI operates and controls the SpicyChat.AI Service from its offices in Canada. The Service is not intended for distribution to or use by any person or entity in any jurisdiction or country where such distribution or use would be contrary to law or regulation. Accordingly, those persons who choose to access the SpicyChat.AI Service from other locations do so on their own initiative and are solely responsible for compliance with local laws, if and to the extent local laws are applicable. These Terms & Conditions (which include and incorporate the SpicyChat.AI Privacy Policy) contains the entire understanding, and supersedes all prior understandings, between You and SpicyChat.AI concerning its subject matter, and cannot be changed or modified by You. The section headings used in this Agreement are for convenience only and will not be given any legal import.

_Notices_

(a) Notice to SpicyChat.AI. You may notify SpicyChat.AI by email at support@spicychat.ai unless a specific email address is given for providing notice. SpicyChat.AI may change its contact information on one or more occasions by posting the change on the Service. Please check the Service for the most current information for notifying the Company.

(b) Notice to You-Electronic Notice. You consent to receive any notice from SpicyChat.AI in electronic form either (1) by email to the last known email address SpicyChat.AI has for You or (2) by posting the notice on a place on the Service chosen for this purpose. You state that any email address You gave SpicyChat.AI for contacting You is a valid email address for receiving notice.

(c) Written notices can be sent to:
i) NextDay AI Incorporated - 4388 Saint-Denis, Suite 200, Montreal, Quebec, H2J2L1, Canada
ii) NextDay AI USA Inc - 2915 Ogletown Road, Suite 4642, Delaware, 19713, USA
iii) NextDay AI EU Ltd - 2 Poreias, Limassol, 3011, Cyprus

_Force Majeure_

SpicyChat.AI is not responsible for any failure to perform if unforeseen circumstances or causes beyond its reasonable control delays or continues to delay its performance, including (a) acts of God, including fire, flood, earthquakes, hurricanes, tropical storms, or other natural disasters; (b) war, riot, arson, embargoes, acts of civil or military authority, or terrorism; (c) fiber cuts; (d) strikes or shortages in transportation, facilities, fuel, energy, labor, or materials; (e) failure of the telecommunications or information services infrastructure; and (f) hacking, SPAM, or any failure of a computer, server, network, or software.

_No Third-Party Beneficiaries_

Except for the Indemnified Parties, who are third-party beneficiaries of this agreement, this agreement does not, and the parties do not intend it to, confer any rights or remedies on any person other than the parties to this agreement.

_Relationship of the Parties_

This agreement does not, and the parties do not intend it to, create a partnership, joint venture, agency, franchise, or employment relationship between the parties and the parties expressly disclaim the existence of any of these relationships between them. Neither party is the agent for the other, and neither party may bind the other on any agreement with a third party.

_Binding Effect_

This agreement benefits and binds the parties and their respective heirs, successors, and permitted assigns.

_Electronic Communications Not Private_

SpicyChat.AI does not provide facilities for sending or receiving confidential electronic communications. You should consider all messages sent to SpicyChat.AI or from SpicyChat.AI as open communications readily accessible to the public. You should not use the Service to send or receive messages that You only intend the sender and named recipients to read. Users or operators of the Service may read all messages You send to the Service regardless of whether they are intended recipients.

_Electronic Signatures_

Any affirmation, assent, or agreement You send through the Service will bind You. You acknowledge that when You click on an "I agree," "I consent," or other similarly worded "button" or entry field with Your mouse, keystroke, or other device, Your agreement or consent will be legally binding and enforceable and the legal equivalent of Your handwritten signature.

_Good standing_
Users who want to gain access to the members-only area of the Service must be a member in good standing. SpicyChat.AI posts the current Fees for the Service on the registration page. SpicyChat.AI may change the Fees at any time. Users may contact SpicyChat.AI at support@spicychat.ai to resolve any billing disputes or to receive further information about the Service.

_Consumer Rights Information-California Residents Only_

In compliance with section 1789 of the California Civil Code, please note the following:

NextDay AI Incorporated. 4388 Saint-Denis, suite 200, Montreal, Quebec, H2J2L1, Canada

support@spicychat.ai // 514-286-0020

_Complaints-California Residents Only._

 You may contact in writing the Complaint Assistance Unit of the Division of Consumer Services of the Department of Consumer Affairs at 1020 North Street, #501, Sacramento, California 95814, or by telephone at +1 (916) 445-1254.

## Prohibited Content

You may not create, generate, upload, request, share, or otherwise make available through the Service any content that is illegal or that violates our Community Guidelines. Prohibited content includes, but is not limited to:

- content that depicts, sexualizes, or otherwise involves minors, including AI-generated or fictional depictions of minors;

- real photographs or AI-generated portraits that depict or resemble actual individuals, regardless of whether those individuals are public or private. AI-generated, edited or modified photographs of real people, including composites, morphs, or deepfakes;

- content that depicts or sexualizes a real, identifiable person in sexual or intimate content, including AI-generated, edited, or deepfake depictions;

- non-consensual sexual activity, or sexual activity involving any person who is unable to give consent;

- content depicting incest or suggesting incestuous relationships;

- bestiality or acts involving animals in a sexual context;

- sexual violence, including rape or the depiction of sexual assault;

- sexual content depicting persons who are intoxicated, drugged, or otherwise incapacitated;

- hate speech, discrimination or hostility towards any race, religion, gender, nationality, or sexual orientation.

This list is not exhaustive. SpicyChat.AI may remove any content that violates this policy or that it otherwise considers objectionable, and may suspend or terminate the account of any user responsible. Further detail is set out in our Community Guidelines.

## Child Sexual Abuse

All abuse notices, including alleged child sexual abuse material (CSAM), should be directed to
support@spicychat.ai.

## Human Trafficking, Sexual Exploitation and Related Offenses

SpicyChat.AI maintains a zero-tolerance policy toward human trafficking, sex trafficking, and the commercial sexual exploitation of any person. SpicyChat.AI does not permit the Service to be used in any manner that is associated with, assists, or facilitates human trafficking, sex trafficking, prostitution, or any related exploitation. All persons depicted in content on the Service must be adults, and all such content must be consensual. Any content found to violate this policy will be removed, and SpicyChat.AI may suspend or terminate the account of any responsible user without notice. Suspected violations may be reported to law enforcement and the appropriate authorities as described under "Law Enforcement" below.

## Law Enforcement

Where SpicyChat.AI becomes aware of apparent child sexual abuse material (CSAM) — including AI-generated or computer-generated depictions of minors — or other apparent child sexual exploitation, it reports such material to the appropriate authorities and child protection organizations as required by applicable law. Suspected violations regarding human trafficking, sex trafficking, and the commercial sexual exploitation of any person may also be reported to appropriate authorities.

SpicyChat.AI otherwise cooperates with law enforcement and responds to valid legal process, and may report conduct that poses an imminent threat to the safety of any person. Law enforcement officials may contact SpicyChat.AI at support@spicychat.ai to submit a request or report. As described under "Legal Compliance and Data Preservation" above, SpicyChat.AI may preserve and disclose content and metadata to comply with applicable law, respond to valid legal requests, and protect the rights and safety of SpicyChat.AI, its users, and the public.

## Complaint and Content Removal Policy

SpicyChat.AI operates a [Complaint and Content Removal Policy](/complaint), which is incorporated into these Terms & Conditions by reference. It describes how to report content or conduct that may be illegal or otherwise violate this agreement, how content removal requests and appeals are handled, and how certain content removal disagreements are resolved by independent review. You state that You will not make any complaint or request that is wholly unjustified, abusive, or made in bad faith. If SpicyChat.AI determines that You have breached this warranty, SpicyChat.AI may suspend or terminate Your account.

## Your Comments and Concerns.

The Service is operated by NextDay AI Incorporated. You should direct all other feedback, comments, requests for technical support, and other communications relating to the Service to us at support@spicychat.ai.

## Entire Agreement

The Agreement constitutes the entire agreement between You and SpicyChat.AI regarding Your use of the Service and supersedes all prior and contemporaneous written or oral agreements between You and SpicyChat.AI.

You may be subject to additional terms and conditions that apply when You use or purchase other SpicyChat.AI's services, which SpicyChat.AI will provide to You at the time of such use or purchase.

## Contact Us

Don't hesitate to contact us if You have any questions.

Via Email: support@spicychat.ai
`,_e=t({default:()=>De}),ve={[l.PixelChat]:me,[l.SecretMate]:he,[l.SpicyChat]:ge},ye=e=>e.replaceAll(/\n/g,`  
`),be=({children:e})=>(0,k.jsx)(`div`,{className:`mb-[20px] whitespace-pre-wrap leading-6`,children:e}),xe=({children:e})=>(0,k.jsx)(`ul`,{className:`m-3 ml-5`,children:e}),Q=({children:e})=>(0,k.jsx)(`li`,{className:`!list-disc`,children:e}),$=e=>({id:t,children:n})=>{let r=t?(0,k.jsx)(`a`,{href:`#${t}`,className:`text-inherit no-underline`,"data-testid":`TermsPage-HeadingLink`,children:n}):n;return w.createElement(e,{id:t,className:`scroll-mt-24`},r)},Se=({children:e,href:t})=>t?(0,k.jsx)(a,{className:`text-link`,to:t,"aria-label":`important-link`,children:e}):(0,k.jsx)(`span`,{children:e}),Ce=[C],we={ul:xe,li:Q,p:be,a:Se,h1:$(`h1`),h2:$(`h2`),h3:$(`h3`),h4:$(`h4`),h5:$(`h5`),h6:$(`h6`)},Te=e=>{var t;let n=decodeURIComponent(e.replace(/^#/,``)).toLowerCase();n&&((t=document.getElementById(n))==null||t.scrollIntoView({behavior:`smooth`,block:`start`}))},Ee=({children:e})=>e?(0,k.jsx)(m,{rehypePlugins:Ce,components:we,children:ye(e.trim())}):(0,k.jsx)(k.Fragment,{}),De=()=>{let e=d.applicationId,{hash:t,key:i}=n();return(0,w.useEffect)(()=>{if(!t)return;let e=window.requestAnimationFrame(()=>{Te(t)});return()=>window.cancelAnimationFrame(e)},[t,i]),(0,k.jsxs)(`div`,{className:`contents`,"data-testid":`TermsPage`,children:[(0,k.jsx)(r,{pageId:`terms`}),(0,k.jsx)(o,{children:(0,k.jsx)(s,{children:(0,k.jsx)(c,{})})}),(0,k.jsx)(Ee,{children:ve[e]??``})]})};export{O as a,V as i,ce as n,Y as r,_e as t};
//# sourceMappingURL=https://sourcemaps.nd-api.com/legal-C4vtN-ov.js.map