// Quick check for VideoAnalyzer configuration in frontend files

const fs = require('fs');
const path = require('path');

const files = [
  'src/constants/agent.tsx',
  'src/pages/agent/constant/index.tsx',
  'src/pages/agent/form-sheet/form-config-map.tsx',
  'src/pages/agent/operator-icon.tsx',
  'src/locales/en.ts',
  'src/locales/zh.ts'
];

console.log('Checking VideoAnalyzer configuration in frontend files:\n');

files.forEach(file => {
  const filePath = path.join(__dirname, file);
  if (fs.existsSync(filePath)) {
    const content = fs.readFileSync(filePath, 'utf8');
    const hasVideoAnalyzer = content.includes('VideoAnalyzer');
    console.log(`✓ ${file}: ${hasVideoAnalyzer ? 'Contains VideoAnalyzer' : '❌ MISSING VideoAnalyzer'}`);

    if (hasVideoAnalyzer) {
      // Check specific configurations
      if (file.includes('constant/index.tsx')) {
        const hasInOperatorList = content.includes('AgentOperatorList') &&
                                   content.match(/AgentOperatorList\s*=\s*\[[\s\S]*?VideoAnalyzer[\s\S]*?\]/);
        console.log(`  - In AgentOperatorList: ${hasInOperatorList ? 'YES' : 'NO'}`);
      }
      if (file.includes('form-config-map.tsx')) {
        const hasFormMapping = content.match(/\[Operator\.VideoAnalyzer\]:\s*\{[\s\S]*?component/);
        console.log(`  - Form mapping: ${hasFormMapping ? 'YES' : 'NO'}`);
      }
    }
  } else {
    console.log(`❌ ${file}: FILE NOT FOUND`);
  }
});

console.log('\n✅ Configuration check complete!');
