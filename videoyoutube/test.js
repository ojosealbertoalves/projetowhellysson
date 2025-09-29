const axios = require('axios');
const fs = require('fs');


async function createCryptoTable() {
    try {
        console.log('📡 Fetching crypto data...');
        
        const response = await axios.get('https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,cardano,solana,chainlink&vs_currencies=usd&include_24hr_change=true');
        
        let html = `
        <html>
        <head>
            <title>Crypto Prices</title>
            <meta charset="UTF-8">
            <link rel="stylesheet" href="styles.css">
        </head>
        <body>
            <h1>Live Crypto Prices 🚀</h1>
            <table>
                <tr>
                    <th>Cryptocurrency</th>
                    <th>Price (USD)</th>
                    <th>24h Change</th>
                </tr>
        `;
        
        Object.entries(response.data).forEach(([coin, data]) => {
            const color = data.usd_24h_change >= 0 ? 'green' : 'red';
            const arrow = data.usd_24h_change >= 0 ? '📈' : '📉';
            
            html += `
                <tr>
                    <td>${coin.toUpperCase()}</td>
                    <td>$${data.usd.toLocaleString()}</td>
                    <td style="color: ${color}">
                        ${arrow} ${data.usd_24h_change.toFixed(2)}%
                    </td>
                </tr>
            `;
        });
        
        html += `
            </table>
            <p style="text-align: center; color: white; margin-top: 20px;">
                Last updated: ${new Date().toLocaleString()}
            </p>
        </body>
        </html>`;
        
        fs.writeFileSync('crypto-table.html', html);
        console.log('✅ Crypto table created successfully!');
        console.log('🌐 Open crypto-table.html in your browser to see the results!');
        
    } catch (error) {
        console.log('❌ Error fetching data:', error.message);
        console.log('💡 Make sure you have internet connection and try again!');
    }
}

// Execute the function
createCryptoTable();